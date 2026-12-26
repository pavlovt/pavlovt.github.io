# Example: storage

File storage: an upload is streamed into the store, a folder of the disk or S3 (s3Storage()), and given back as a download only to its owner.

## examples/storage/app.ts

```ts
/**
 * File storage: an upload is streamed into the store, a folder of the disk or S3
 * (s3Storage()), and given back as a download only to its owner.
 *
 * Guide: docs/storage.md
 *
 * Not like Nest: no multer storage engine and no `StreamableFile`. A service injects `Storage`
 * and calls `put`, `get` and `delete` with a key that the application made. The name and the
 * type that a client sends are claims: the name is only shown, and the file is sent back as a
 * download that a browser does not look into.
 */

import { randomUUID } from 'node:crypto'
import {
  type AppOptions,
  BadRequestException,
  BodyLimit,
  Controller,
  Delete,
  Get,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Post,
} from 'hinojs'
import { auth, callerKey, SignedIn } from 'hinojs/auth'
import { ApiBody } from 'hinojs/openapi'
import { diskStorage, Storage, type StorageAdapter, storage } from 'hinojs/storage'
import { type UploadFile, uploadParts } from 'hinojs/upload'
import type { Context } from 'hono'
import { z } from 'zod'

const MiB = 1024 * 1024

interface Document {
  id: string
  owner: string
  /** The client's name for it. For people to read: no key is made from it. */
  name: string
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
export class Documents {
  readonly #files = inject(Storage)
  /** Stands for a table of the database. */
  readonly #documents = new Map<string, Document>()

  async add(owner: string, part: UploadFile): Promise<Document> {
    const id = randomUUID()
    // Read as it is stored. A file over the limit fails the stream, and then nothing is stored.
    await this.#files.put(`documents/${id}`, part.stream, { contentType: typeOf(part.contentType) })
    const document = { id, owner, name: part.filename || 'document' }
    this.#documents.set(id, document)
    return document
  }

  // A document of somebody else is not found. An id that is hard to guess is no permission.
  #own(id: string, owner: string): Document {
    const document = this.#documents.get(id)
    if (document?.owner !== owner) throw new NotFoundException('No such document')
    return document
  }

  async open(id: string, owner: string) {
    const { name } = this.#own(id, owner)
    const file = await this.#files.get(`documents/${id}`)
    if (!file) throw new NotFoundException('No such document')
    return { ...file, name }
  }

  async remove(id: string, owner: string): Promise<void> {
    this.#own(id, owner)
    this.#documents.delete(id)
    await this.#files.delete(`documents/${id}`)
  }
}

/**
 * The type of an upload is any text that the client chose, and `put` throws for one that is no
 * header value. What does not look like a content type is kept as bytes.
 */
const typeOf = (claim: string) =>
  /^[\w.+-]{1,100}\/[\w.+-]{1,100}$/.test(claim) ? claim : 'application/octet-stream'

const byId = { params: z.object({ id: z.uuid() }) }

// Characters that turn the direction of a text can make "exe" look as if it were not the end.
const shown = (name: string) => name.replace(/[\p{Cs}\u202A-\u202E\u2066-\u2069]/gu, '_')

const attachment = (name: string) =>
  `attachment; filename*=UTF-8''${encodeURIComponent(shown(name)).replace(/['()*]/g, (char) => `%${char.charCodeAt(0).toString(16)}`)}`

@Controller('documents')
export class DocumentController {
  readonly #documents = inject(Documents)

  // No `body` schema: that would read the file into memory first.
  @Post()
  @BodyLimit(101 * MiB) // the whole form, so a little more than the file
  @ApiBody({ schema: z.object({ file: z.file() }) })
  async add(_input: Input, c: Context) {
    for await (const part of uploadParts(c, { maxFileSize: 100 * MiB, maxFiles: 1 })) {
      // `return await`: leaving the loop closes the request, so the file has to be stored by then.
      if (part.kind === 'file' && part.name === 'file') return await this.#documents.add(Caller.get(c), part)
    }
    throw new BadRequestException('The form has no file in the field "file"')
  }

  @Get(':id', byId)
  async download({ params }: Input<typeof byId>, c: Context) {
    const file = await this.#documents.open(params.id, Caller.get(c))
    return c.body(file.stream, 200, {
      'content-type': file.contentType,
      'content-length': String(file.size),
      // Saved and not opened, and not guessed at: the type is only what the client said.
      'content-disposition': attachment(file.name),
      'x-content-type-options': 'nosniff',
    })
  }

  @Delete(':id', byId)
  async remove({ params }: Input<typeof byId>, c: Context) {
    await this.#documents.remove(params.id, Caller.get(c))
  }
}

/** Files in `folder`, or in the store that is given. */
export const options = (folder: string, adapter: StorageAdapter = diskStorage(folder)) =>
  ({
    controllers: [DocumentController],
    providers: [Documents],
    plugins: [signIn(), storage({ adapter })],
    guards: [SignedIn],
    requireGuards: true,
  }) satisfies AppOptions
```

## examples/storage/main.ts

```ts
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { createApp } from 'hinojs'
import { listen } from 'hinojs/node'
import { s3Storage } from 'hinojs/storage/s3'
import { options } from './app.js'

const { S3_URL, S3_REGION = 'us-east-1', S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY } = process.env
// With S3_URL, the URL of a bucket, the files are there. Without it, in a folder of this machine.
const s3 = S3_URL
  ? s3Storage({
      url: S3_URL,
      region: S3_REGION,
      accessKeyId: S3_ACCESS_KEY_ID ?? '',
      secretAccessKey: S3_SECRET_ACCESS_KEY ?? '',
    })
  : undefined

const app = await createApp(options(process.env.FILES ?? join(tmpdir(), 'hino-storage'), s3))

await listen(app, { port: Number(process.env.PORT ?? 3000) })
```

## examples/storage/app.test.ts

```ts
import { mkdtemp, readdir, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { signedInAs } from 'hinojs/auth'
import { memoryStorage } from 'hinojs/storage'
import { createTestApp } from 'hinojs/testing'
import { afterEach, beforeEach, expect, test } from 'vitest'
import { options } from './app.js'

// The tests are signed in as one user, unless they say otherwise.
const ada = signedInAs('ada')

let folder: string
beforeEach(async () => {
  folder = await mkdtemp(join(tmpdir(), 'hino-storage-'))
})
afterEach(() => rm(folder, { recursive: true, force: true }))

const form = (file: File) => {
  const body = new FormData()
  body.append('file', file)
  return { method: 'POST', body }
}

test('a document is stored, comes back as a download and can be removed', async () => {
  const app = await createTestApp({ ...options(folder), overrides: [ada] })
  const page = new File(['<script>alert(1)</script>'], '../../it’s.html', { type: 'text/html' })
  const created = await app.request('/documents', form(page))
  expect(created.status).toBe(201)
  const { id } = (await created.json()) as { id: string }
  // The key is the application's, whatever the file was called.
  expect(await readdir(folder)).toEqual([`documents+${id}`])

  const got = await app.request(`/documents/${id}`)
  expect(await got.text()).toBe('<script>alert(1)</script>')
  expect(got.headers.get('content-type')).toBe('text/html')
  expect(got.headers.get('content-length')).toBe('25')
  expect(got.headers.get('x-content-type-options')).toBe('nosniff')
  expect(got.headers.get('content-disposition')).toMatch(/^attachment; filename\*=UTF-8''it%E2%80%99s/)

  expect((await app.request(`/documents/${id}`, { method: 'DELETE' })).status).toBe(204)
  expect((await app.request(`/documents/${id}`)).status).toBe(404)
  expect(await readdir(folder)).toEqual([])
})

test('a type that is no content type is kept as bytes, not answered with a 500', async () => {
  const app = await createTestApp({ ...options(folder), overrides: [ada] })
  const body = [
    '--B',
    'content-disposition: form-data; name="file"; filename="a"',
    'content-type: é/x',
    '',
    'x',
    '--B--',
    '',
  ].join('\r\n')
  const headers = { 'content-type': 'multipart/form-data; boundary=B' }
  const created = await app.request('/documents', { method: 'POST', headers, body })
  expect(created.status).toBe(201)
  const { id } = (await created.json()) as { id: string }
  const got = await app.request(`/documents/${id}`)
  expect(got.headers.get('content-type')).toBe('application/octet-stream')
  await got.body?.cancel()
})

test('a form without the file is refused', async () => {
  const app = await createTestApp({ ...options(folder), overrides: [ada] })
  const body = new FormData()
  body.append('other', 'x')
  expect((await app.request('/documents', { method: 'POST', body })).status).toBe(400)
})

test('a test can keep the files in memory', async () => {
  const app = await createTestApp({ ...options('unused', memoryStorage()), overrides: [ada] })
  const form = new FormData()
  form.set('file', new File(['hello'], 'note.txt', { type: 'text/plain' }))
  const created = await app.request('/documents', { method: 'POST', body: form })
  const { id } = (await created.json()) as { id: string }
  expect(await (await app.request(`/documents/${id}`)).text()).toBe('hello')
})

test('somebody who is not signed in gets nothing', async () => {
  const app = await createTestApp(options(folder))
  expect((await app.request('/documents/00000000-0000-4000-8000-000000000000')).status).toBe(401)
})
```
