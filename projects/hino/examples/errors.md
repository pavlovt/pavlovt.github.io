# Example: errors

Errors: exceptions become RFC 9457 problem documents, and mapError turns the errors of your own services into HTTP errors in one place.

## examples/errors/app.ts

```ts
/**
 * Errors: exceptions become RFC 9457 problem documents, and `mapError` turns the errors of
 * your own services into HTTP errors in one place.
 *
 * Guide: docs/errors.md
 *
 * Not like Nest: no exception filters, no `@Catch()`, no `@UseFilters()`. The exception
 * classes have Nest's names, but the body is `application/problem+json`, not
 * `{ statusCode, message, error }`.
 */
import {
  type AppOptions,
  Controller,
  createApp,
  Get,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Post,
  UnprocessableEntityException,
} from 'hinojs'
import { z } from 'zod'

// Services throw errors that say what went wrong in their own terms. They know no HTTP.
export class AccountNotFound extends Error {
  constructor(readonly id: number) {
    super(`No account with id ${id}`)
  }
}

export class InsufficientFunds extends Error {
  constructor(readonly missing: number) {
    super('Not enough money')
  }
}

@Injectable()
export class Accounts {
  private balances = new Map<number, number>([[1, 100]])

  balance(id: number) {
    const balance = this.balances.get(id)
    if (balance === undefined) throw new AccountNotFound(id)
    return balance
  }

  withdraw(id: number, amount: number) {
    const balance = this.balance(id)
    if (amount > balance) throw new InsufficientFunds(amount - balance)
    this.balances.set(id, balance - amount)
    return balance - amount
  }
}

const withdraw = {
  params: z.object({ id: z.coerce.number() }),
  body: z.object({ amount: z.number().positive() }),
}

@Controller('accounts')
export class AccountController {
  private accounts = inject(Accounts)

  @Post(':id/withdrawals', withdraw)
  withdraw({ params, body }: Input<typeof withdraw>) {
    return { balance: this.accounts.withdraw(params.id, body.amount) }
  }

  // A handler can also throw an HTTP exception itself.
  @Get('closed')
  closed() {
    throw new NotFoundException('That account was closed')
  }

  // Anything else is a 500. Its message is logged and never sent.
  @Get('broken')
  broken() {
    throw new Error('connection string: postgres://admin:hunter2@db')
  }
}

export const options = {
  controllers: [AccountController],
  // Called for every error that is not already an HTTP exception. Return nothing for a 500.
  mapError(error) {
    if (error instanceof AccountNotFound) return new NotFoundException(error.message)
    if (error instanceof InsufficientFunds) {
      // An object adds fields to the problem document; `type` names the kind of problem.
      return new UnprocessableEntityException(
        { detail: error.message, missing: error.missing },
        { type: 'https://example.com/problems/insufficient-funds' },
      )
    }
    return undefined
  },
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/errors/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/errors/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { options } from './app.js'

const withdraw = (amount: number) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ amount }),
})

test('errors of the application are mapped to problem documents', async () => {
  const app = await createTestApp(options)

  expect(await (await app.request('/accounts/1/withdrawals', withdraw(30))).json()).toEqual({ balance: 70 })

  const missing = await app.request('/accounts/9/withdrawals', withdraw(1))
  expect(missing.status).toBe(404)
  expect(missing.headers.get('content-type')).toBe('application/problem+json')
  expect(await missing.json()).toEqual({
    type: 'about:blank',
    title: 'Not Found',
    status: 404,
    detail: 'No account with id 9',
  })

  const poor = await app.request('/accounts/1/withdrawals', withdraw(500))
  expect(poor.status).toBe(422)
  expect(await poor.json()).toEqual({
    type: 'https://example.com/problems/insufficient-funds',
    title: 'Unprocessable Entity',
    status: 422,
    detail: 'Not enough money',
    missing: 430,
  })
})

test('an HTTP exception is sent as it is, and an unknown error never leaks', async () => {
  const app = await createTestApp(options)

  expect(await (await app.request('/accounts/closed')).json()).toMatchObject({ status: 404 })

  const broken = await app.request('/accounts/broken')
  expect(broken.status).toBe(500)
  expect(await broken.text()).not.toContain('hunter2')
})
```
