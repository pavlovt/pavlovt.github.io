# Example: websockets

WebSockets: a chat with rooms behind a cookie login, with a schema for each event of each direction, a service that sends to a room, and a sign-out that closes the sockets.

## examples/websockets/app.ts

```ts
/**
 * WebSockets: a chat with rooms behind a cookie login, with a schema for each event of each
 * direction, a service that sends to a room, and a sign-out that closes the sockets.
 *
 * Guide: docs/websockets.md
 *
 * Not like Nest: no gateway class and no `@SubscribeMessage()`. A socket is a route of a
 * controller, its method runs once for each connection, and it returns one handler for each event.
 */
import { randomUUID } from 'node:crypto'
import {
  type AppOptions,
  Controller,
  createApp,
  Get,
  HttpCode,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Post,
  Public,
} from 'hinojs'
import { auth, callerKey, SignedIn } from 'hinojs/auth'
import { memoryTransport } from 'hinojs/events'
import { type Connection, type Handlers, Socket, Sockets, sockets } from 'hinojs/ws'
import type { Context } from 'hono'
import { deleteCookie, getCookie, setCookie } from 'hono/cookie'
import { z } from 'zod'
import { page } from './page.js'

export interface User {
  name: string
}
export const Caller = callerKey<User>()

/** Stands for a session store: whoever gives a name is signed in as that name. */
@Injectable()
export class Sessions {
  private users = new Map<string, User>()

  start(name: string): string {
    const id = randomUUID()
    this.users.set(id, { name })
    return id
  }
  find(id: string | undefined): User | null {
    return (id !== undefined && this.users.get(id)) || null
  }
  end(id: string | undefined) {
    if (id !== undefined) this.users.delete(id)
  }
}

const chat = {
  params: z.object({ room: z.string().regex(/^[a-z]{1,20}$/) }),
  // What a client may send, and what the server sends: a schema for the data of each event.
  receive: {
    say: z.object({ text: z.string().trim().min(1).max(500) }),
    typing: z.undefined(),
  },
  send: {
    said: z.object({ from: z.string(), text: z.string(), at: z.date() }),
    typing: z.object({ from: z.string() }),
    joined: z.object({ name: z.string() }),
    left: z.object({ name: z.string() }),
  },
}

@Controller('chat')
export class ChatController {
  @Socket(':room', chat)
  async join(
    { params }: Input<typeof chat>,
    socket: Connection<typeof chat>,
  ): Promise<Handlers<typeof chat>> {
    // The guards have run, and nothing is open yet: what is thrown here is an HTTP error.
    if (params.room === 'cellar') throw new NotFoundException('No such room')
    const { name } = Caller.get(socket.c)
    const room = socket.room(params.room)

    socket.join(params.room)
    await room.except(socket).send('joined', { name })
    socket.onClose(() => room.send('left', { name }))

    return {
      say: ({ text }) => room.send('said', { from: name, text, at: new Date() }),
      typing: () => room.except(socket).send('typing', { from: name }),
    }
  }
}

/** Sends to a room without a connection: from a route here, and as well from a job or a consumer. */
@Injectable()
export class Announcements {
  private rooms = inject(Sockets).of(ChatController, 'join')

  announce(room: string, text: string) {
    return this.rooms.room(room).send('said', { from: 'the house', text, at: new Date() })
  }
}

const announcement = { body: z.object({ room: z.string(), text: z.string() }) }
const signIn = { body: z.object({ name: z.string().regex(/^[a-z]{1,20}$/) }) }

@Controller()
export class SiteController {
  private sessions = inject(Sessions)
  private announcements = inject(Announcements)
  private sockets = inject(Sockets)

  @Public()
  @Get()
  home(_input: Input, c: Context) {
    return c.html(page)
  }

  @Public()
  @Post('sign-in', signIn)
  @HttpCode(204)
  signIn({ body }: Input<typeof signIn>, c: Context) {
    setCookie(c, 'session', this.sessions.start(body.name), { httpOnly: true, sameSite: 'Lax', path: '/' })
  }

  @Post('sign-out')
  async signOut(_input: Input, c: Context) {
    this.sessions.end(getCookie(c, 'session'))
    deleteCookie(c, 'session')
    // The guards of an open socket do not run again, so it is closed here, on every instance.
    await this.sockets.disconnect(Caller.get(c).name)
  }

  @Post('announcements', announcement)
  @HttpCode(204)
  async announce({ body }: Input<typeof announcement>) {
    await this.announcements.announce(body.room, body.text)
  }
}

export const options = (): AppOptions => ({
  controllers: [ChatController, SiteController],
  plugins: [
    auth<User>({
      authenticator: () => {
        const sessions = inject(Sessions)
        return { authenticate: (c) => sessions.find(getCookie(c, 'session')) }
      },
    }),
    sockets({
      // Whose a socket is: for the number that one user may have open, and for disconnect().
      caller: (c) => Caller.find(c)?.name,
      // Only pages of the same host may open one, which is the default. For a page of another host:
      // origins: ['https://chat.example.com'],
      // One instance. For several: redisTransport(redis, { channel: 'chat:sockets' })
      transport: memoryTransport(),
      // What one socket and one user may do: a message of 16 KiB, 20 messages in 10 seconds,
      // and 5 sockets open. A socket that sends more is closed.
      maxMessage: 16 * 1024,
      rate: { limit: 20, window: 10_000 },
      maxPerCaller: 5,
    }),
  ],
  guards: [SignedIn],
  requireGuards: true,
})

export const buildApp = () => createApp(options())
```

## examples/websockets/main.ts

```ts
// npx tsx examples/websockets/main.ts, then open http://localhost:3000 in two windows.
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: Number(process.env.PORT ?? 3000) })
```

## examples/websockets/app.test.ts

```ts
import { signedInAs } from 'hinojs/auth'
import { connect, createTestApp, SocketRefused } from 'hinojs/testing'
import { beforeEach, expect, test } from 'vitest'
import { options } from './app.js'

// The header `x-user` says who is signed in, in place of the cookie.
const as = (name: string) => ({ headers: { 'x-user': name } })
const build = () =>
  createTestApp({
    ...options(),
    overrides: [
      signedInAs((c) => {
        const name = c.req.header('x-user')
        return name ? { name } : null
      }),
    ],
  })
let app: Awaited<ReturnType<typeof build>>
beforeEach(async () => {
  app = await build()
})

test('what one says, everyone in the room hears', async () => {
  const ada = await connect(app, '/chat/lobby', as('ada'))
  const grace = await connect(app, '/chat/lobby', as('grace'))
  expect(await ada.next()).toEqual({ event: 'joined', data: { name: 'grace' } })

  grace.send('say', { text: ' hello ' })
  for (const socket of [ada, grace]) {
    expect(await socket.next('said')).toEqual({
      event: 'said',
      data: { from: 'grace', text: 'hello', at: expect.any(String) },
    })
  }
  grace.close()
  expect(await ada.next()).toEqual({ event: 'left', data: { name: 'grace' } })
})

test('an invalid message is answered, and does not reach the room', async () => {
  const ada = await connect(app, '/chat/lobby', as('ada'))
  ada.send('say', { text: '' })
  expect((await ada.next()).data).toMatchObject({ status: 400, event: 'say', errors: [{ path: 'text' }] })
  expect(ada.messages).toHaveLength(1)
})

test('nobody gets in without a session, or into a room that does not exist', async () => {
  const refused = await connect(app, '/chat/lobby').catch((error) => error)
  expect(refused).toBeInstanceOf(SocketRefused)
  expect(refused.status).toBe(401)
  await expect(connect(app, '/chat/cellar', as('ada'))).rejects.toMatchObject({ status: 404 })
})

test('a route sends to a room', async () => {
  const ada = await connect(app, '/chat/lobby', as('ada'))
  const response = await app.request('/announcements', {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'x-user': 'grace' },
    body: JSON.stringify({ room: 'lobby', text: 'Dinner' }),
  })
  expect(response.status).toBe(204)
  expect((await ada.next('said')).data).toMatchObject({ from: 'the house', text: 'Dinner' })
})

test('signing out closes the sockets of that user', async () => {
  const ada = await connect(app, '/chat/lobby', as('ada'))
  const grace = await connect(app, '/chat/lobby', as('grace'))
  await app.request('/sign-out', { method: 'POST', ...as('ada') })
  expect(await ada.closed).toEqual({ code: 4401, reason: 'Signed out' })
  expect(await grace.next('left')).toEqual({ event: 'left', data: { name: 'ada' } })
})
```

## examples/websockets/page.ts

```ts
/** A page that uses the chat with the browser's own `WebSocket`. A bundled front end would use `hinojs/client`. */
export const page = `<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Chat</title>
<form id="form"><input id="text" placeholder="Your name, a to z" autocomplete="off"> <button>Send</button></form>
<ul id="lines"></ul>
<script type="module">
const line = (text) => {
  const item = document.createElement('li')
  item.textContent = text
  document.querySelector('#lines').append(item)
}
let socket
form.onsubmit = async (event) => {
  event.preventDefault()
  const value = text.value
  text.value = ''
  if (socket) return socket.send(JSON.stringify({ event: 'say', data: { text: value } }))
  const answer = await fetch('/sign-in', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ name: value }),
  })
  if (!answer.ok) return line('A name is 1 to 20 letters, a to z')
  // The cookie goes with the handshake by itself.
  socket = new WebSocket(location.origin.replace(/^http/, 'ws') + '/chat/lobby')
  socket.onopen = () => line('You are in the lobby')
  socket.onclose = ({ code }) => { socket = undefined; line('Closed: ' + code) }
  socket.onmessage = (message) => {
    const { event, data } = JSON.parse(message.data)
    if (event === 'said') line(data.from + ': ' + data.text)
    if (event === 'joined' || event === 'left') line(data.name + ' ' + event)
    if (event === 'error') line(data.detail ?? data.title)
  }
}
</script>
</html>`
```
