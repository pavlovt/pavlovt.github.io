# Example: uploads

Uploads: a small file checked by the route's schema, a large one streamed to disk without holding it in memory, and both sent back in a way that a browser cannot be tricked with.

## examples/uploads/app.ts

```ts
/**
 * Uploads: a small file checked by the route's schema, a large one streamed to disk without
 * holding it in memory, and both sent back in a way that a browser cannot be tricked with.
 *
 * Guide: docs/uploads.md
 *
 * Not like Nest: no `FileInterceptor`, no `@UploadedFile()`, no `ParseFilePipe` and no multer.
 * A small file is a field of the `body` schema, `z.file()`. A large one is read in the handler
 * with `uploadParts(c, limits)`. What the client says about a file, its name and its type, is
 * a claim: the name is only ever shown, and the type is read from the content.
 */

import { randomUUID } from 'node:crypto'
import { createReadStream, createWriteStream } from 'node:fs'
import { mkdir, open, rename, rm } from 'node:fs/promises'
import { join } from 'node:path'
import { Readable } from 'node:stream'
import { pipeline } from 'node:stream/promises'
import {
  type AppOptions,
  BadRequestException,
  BodyLimit,
  Controller,
  createToken,
  Get,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Post,
} from 'hinojs'
import { auth, callerKey, SignedIn } from 'hinojs/auth'
import { ApiBody } from 'hinojs/openapi'
import { uploadParts } from 'hinojs/upload'
import type { Context } from 'hono'
import { z } from 'zod'

const MiB = 1024 * 1024

/** The folder of the files. Not one that a web server serves by itself. */
export const UploadFolder = createToken<string>('UploadFolder')

/** What a file is, by its first bytes. Only what the app takes is known here. */
function typeOf(head: Uint8Array): string | undefined {
  const text = Buffer.from(head).toString('latin1')
  if (text.startsWith('\x89PNG\r\n\x1a\n')) return 'image/png'
  if (text.startsWith('\xff\xd8\xff')) return 'image/jpeg'
  if (text.slice(4, 8) === 'ftyp') return 'video/mp4'
  return undefined
}

export interface StoredFile {
  id: string
  /** The client's name for it. For people to read: no path is made from it. */
  name: string
  type: string
}

// In place of a real sign-in, which the examples auth-jwt and better-auth have: a token names
// the user. Every record below has an owner, and is looked up together with the caller.
const tokens = new Map([
  ['token-of-ada', 'ada'],
  ['token-of-bob', 'bob'],
])
export const Caller = callerKey<string>()
const signIn = () =>
  auth<string>({
    authenticator: () => ({
      challenge: 'Bearer',
      authenticate: (c) => tokens.get(c.req.header('authorization')?.replace(/^Bearer /, '') ?? ''),
    }),
  })

@Injectable()
export class FileStore {
  readonly #folder = inject(UploadFolder)
  /** Stands for a table of the database. */
  readonly #files = new Map<string, StoredFile & { owner: string }>()

  /** Writes the content, and keeps it only when all of it has come and it is what is allowed. */
  async save(
    owner: string,
    name: string,
    content: ReadableStream<Uint8Array>,
    allowed: string[],
  ): Promise<StoredFile> {
    const id = randomUUID()
    const part = join(this.#folder, `${id}.part`)
    await mkdir(this.#folder, { recursive: true })
    try {
      // Fails when the file is too large or the client goes away, so half a file never stays.
      await pipeline(content, createWriteStream(part, { flags: 'wx' }))
      const type = typeOf(await this.#head(part))
      if (!type || !allowed.includes(type)) {
        throw new BadRequestException(`The content of the file is not ${allowed.join(' or ')}`)
      }
      await rename(part, join(this.#folder, id))
      const file = { id, name, type }
      this.#files.set(id, { ...file, owner })
      return file
    } catch (error) {
      await rm(part, { force: true })
      throw error
    }
  }

  async #head(path: string): Promise<Uint8Array> {
    const file = await open(path)
    try {
      const { buffer, bytesRead } = await file.read(new Uint8Array(12), 0, 12, 0)
      return buffer.subarray(0, bytesRead)
    } finally {
      await file.close()
    }
  }

  /** A file of somebody else is not found. */
  find(id: string, owner: string): StoredFile {
    const file = this.#files.get(id)
    if (file?.owner !== owner) throw new NotFoundException('No such file')
    return file
  }

  content(file: StoredFile): ReadableStream<Uint8Array> {
    return Readable.toWeb(createReadStream(join(this.#folder, file.id))) as ReadableStream<Uint8Array>
  }
}

const picture = {
  body: z.object({
    title: z.string().min(1),
    // The type is what the client says. `FileStore` looks at the content as well.
    picture: z
      .file()
      .max(2 * MiB, 'At most 2 MB')
      .mime(['image/png', 'image/jpeg']),
  }),
}

const byId = { params: z.object({ id: z.uuid() }) }

// Characters that turn the direction of a text can make "exe" look as if it were not the end.
const shown = (name: string) => name.replace(/[\p{Cs}\u202A-\u202E\u2066-\u2069]/gu, '_')

@Controller()
export class FileController {
  readonly #files = inject(FileStore)

  // A small file, held in memory: a field of the body like any other.
  @Post('pictures', picture)
  @BodyLimit(3 * MiB) // the whole form, so a little more than the file. The default is 1 MiB
  async addPicture({ body }: Input<typeof picture>, c: Context) {
    const { picture: file, title } = body
    return {
      title,
      ...(await this.#files.save(Caller.get(c), file.name, file.stream(), ['image/png', 'image/jpeg'])),
    }
  }

  // A large file, written to disk as it arrives. No `body` schema: that would read it first.
  @Post('videos')
  @BodyLimit(2 * 1024 * MiB)
  @ApiBody({ schema: z.object({ video: z.file().mime('video/mp4') }) })
  async addVideo(_input: Input, c: Context) {
    for await (const part of uploadParts(c, { maxFileSize: 2000 * MiB, maxFiles: 1 })) {
      if (part.kind === 'file' && part.name === 'video') {
        // `return await`: leaving the loop closes the request, so the file has to be done by then.
        return await this.#files.save(Caller.get(c), part.filename ?? 'video', part.stream, ['video/mp4'])
      }
    }
    throw new BadRequestException('The form has no file in the field "video"')
  }

  @Get('files/:id', byId)
  download({ params }: Input<typeof byId>, c: Context) {
    const file = this.#files.find(params.id, Caller.get(c))
    return c.body(this.#files.content(file), 200, {
      // The type that the app found, and the browser is told not to look for another.
      'content-type': file.type,
      'x-content-type-options': 'nosniff',
      // Saved and not opened, so a file never runs as a page of this site.
      'content-disposition': `attachment; filename*=UTF-8''${encodeURIComponent(shown(file.name)).replace(/['()*]/g, (char) => `%${char.charCodeAt(0).toString(16)}`)}`,
    })
  }
}

export const options = (folder: string) =>
  ({
    controllers: [FileController],
    providers: [{ provide: UploadFolder, useValue: folder }],
    plugins: [signIn()],
    guards: [SignedIn],
    requireGuards: true,
  }) satisfies AppOptions
```

## examples/uploads/main.ts

```ts
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { createApp } from 'hinojs'
import { listen } from 'hinojs/node'
import { options } from './app.js'

const app = await createApp(options(process.env.UPLOADS ?? join(tmpdir(), 'hino-uploads')))

await listen(app, { port: Number(process.env.PORT ?? 3000) })
```

## examples/uploads/app.test.ts

```ts
import { mkdtemp, readdir, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { signedInAs } from 'hinojs/auth'
import { createTestApp } from 'hinojs/testing'
import { afterEach, beforeEach, expect, test } from 'vitest'
import { options } from './app.js'

// The tests are signed in as one user, unless they say otherwise.
const ada = signedInAs('ada')

let folder: string
beforeEach(async () => {
  folder = await mkdtemp(join(tmpdir(), 'hino-uploads-'))
})
afterEach(() => rm(folder, { recursive: true, force: true }))

const png = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 1, 2, 3])
const mp4 = new Uint8Array([0, 0, 0, 24, 0x66, 0x74, 0x79, 0x70, 1, 2, 3])

const form = (fields: Record<string, string | File>) => {
  const body = new FormData()
  for (const [name, value] of Object.entries(fields)) body.append(name, value)
  return { method: 'POST', body }
}

test('a picture is kept, and comes back as a download with the type of its content', async () => {
  const app = await createTestApp({ ...options(folder), overrides: [ada] })
  const picture = new File([png], '../it’s me.png', { type: 'image/png' })
  const created = await app.request('/pictures', form({ title: 'Me', picture }))
  expect(created.status).toBe(201)
  const { id } = (await created.json()) as { id: string }
  // On disk it has the name that the app made.
  expect(await readdir(folder)).toEqual([id])

  const file = await app.request(`/files/${id}`)
  expect(new Uint8Array(await file.arrayBuffer())).toEqual(png)
  expect(file.headers.get('content-type')).toBe('image/png')
  expect(file.headers.get('x-content-type-options')).toBe('nosniff')
  expect(file.headers.get('content-disposition')).toMatch(/^attachment; filename\*=UTF-8''/)
})

test('a file that only says it is a picture is refused, and nothing of it stays', async () => {
  const app = await createTestApp({ ...options(folder), overrides: [ada] })
  const page = '<script>alert(1)</script>'
  const honest = new File([page], 'page.html', { type: 'text/html' })
  const refused = await app.request('/pictures', form({ title: 'Me', picture: honest }))
  expect(await refused.json()).toMatchObject({ status: 400, errors: [{ in: 'body', path: 'picture' }] })

  const lying = new File([page], 'me.png', { type: 'image/png' })
  expect((await app.request('/pictures', form({ title: 'Me', picture: lying }))).status).toBe(400)
  expect(await readdir(folder)).toEqual([])
})

test('a video is streamed to disk, and a cut connection leaves nothing', async () => {
  const app = await createTestApp({ ...options(folder), overrides: [ada] })
  const video = new File([mp4, new Uint8Array(3 * 1024 * 1024)], 'film.mp4', { type: 'video/mp4' })
  const created = await app.request('/videos', form({ video }))
  expect(await created.json()).toMatchObject({ name: 'film.mp4', type: 'video/mp4' })
  expect((await readdir(folder)).length).toBe(1)

  const whole = new Request('http://localhost/videos', form({ video }))
  const start = (await whole.clone().arrayBuffer()).slice(0, 1_000_000)
  const cut = await app.request('/videos', { method: 'POST', headers: whole.headers, body: start })
  expect(cut.status).toBe(400)
  expect((await readdir(folder)).length).toBe(1)
})

test('a file of somebody else is not found', async () => {
  const app = await createTestApp(options(folder))
  const picture = new File([png], 'me.png', { type: 'image/png' })
  const as = (name: string) => ({ authorization: `Bearer token-of-${name}` })
  const created = await app.request('/pictures', { ...form({ title: 'Me', picture }), headers: as('ada') })
  const { id } = (await created.json()) as { id: string }

  expect((await app.request(`/files/${id}`, { headers: as('bob') })).status).toBe(404)
  expect((await app.request(`/files/${id}`, { headers: as('ada') })).status).toBe(200)
})
```
