# Example: opentelemetry

OpenTelemetry: a trace from a request through a queue to the consumer, with a span of the app's own, metrics, and the trace's id in each log line.

## examples/opentelemetry/app.ts

```ts
/**
 * OpenTelemetry: a trace from a request through a queue to the consumer, with a span of the
 * app's own, metrics, and the trace's id in each log line.
 *
 * Guide: docs/opentelemetry.md
 *
 * Not like Nest: no `nestjs-otel` module and no `@Span()` decorator. `otel()` in `plugins` makes
 * the spans for requests, jobs, schedules and events, and a span of your own is a call to
 * `@opentelemetry/api`. The SDK, which sends them somewhere, is started in `telemetry.ts`.
 */
import { SpanStatusCode, trace } from '@opentelemetry/api'
import {
  type AppOptions,
  Controller,
  createApp,
  HttpCode,
  Injectable,
  type Input,
  inject,
  Logger,
  Post,
} from 'hinojs'
import { otel } from 'hinojs/otel'
import { Consume, createQueue, Queues, queues } from 'hinojs/queue'
import { z } from 'zod'

const Receipt = z.object({ order: z.string() })
export const Receipts = createQueue('receipts', Receipt, { attempts: 3 })

const tracer = trace.getTracer('shop')

@Injectable()
export class Payments {
  // A span of the app's own. It is a child of the request's, because that one is active here.
  charge(order: string): Promise<string> {
    return tracer.startActiveSpan('charge card', async (span) => {
      try {
        if (order === 'declined') throw new Error('The card was declined')
        span.setAttribute('shop.payment.provider', 'test')
        return `payment-${order}`
      } catch (error) {
        span.setStatus({ code: SpanStatusCode.ERROR })
        throw error
      } finally {
        span.end()
      }
    })
  }
}

const pay = { params: z.object({ order: z.string() }) }

@Controller('orders')
export class OrderController {
  private payments = inject(Payments)
  private queues = inject(Queues)

  @Post(':order/pay', pay)
  @HttpCode(202)
  async pay({ params }: Input<typeof pay>) {
    const payment = await this.payments.charge(params.order)
    // The trace goes with the job, beside its payload.
    await this.queues.add(Receipts, { order: params.order })
    return { payment }
  }
}

@Injectable()
export class ReceiptSender {
  private log = inject(Logger)

  @Consume(Receipts)
  send(receipt: z.infer<typeof Receipt>) {
    // The line has `trace_id` and `span_id`: the trace is that of the request which paid.
    this.log.info('Receipt sent', { order: receipt.order })
  }
}

export const options = {
  controllers: [OrderController],
  providers: [ReceiptSender],
  accessLog: true,
  // `clientAddress` puts the caller's address on the span: personal data, so it is off by default.
  plugins: [otel({ clientAddress: true }), queues()],
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/opentelemetry/main.ts

```ts
// First, so that the SDK is there when the app boots.
import './telemetry.js'
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: Number(process.env.PORT ?? 3000) })
```

## examples/opentelemetry/app.test.ts

```ts
import { context, propagation, trace } from '@opentelemetry/api'
import { AsyncLocalStorageContextManager } from '@opentelemetry/context-async-hooks'
import { W3CTraceContextPropagator } from '@opentelemetry/core'
import { InMemorySpanExporter, SimpleSpanProcessor, TracerProvider } from '@opentelemetry/sdk-trace'
import { otel } from 'hinojs/otel'
import { memoryQueue, queues } from 'hinojs/queue'
import { createTestApp } from 'hinojs/testing'
import { afterEach, beforeAll, expect, test } from 'vitest'
import { options } from './app.js'

// The parts of an SDK that a test needs, with an exporter that keeps the spans in memory.
const exporter = new InMemorySpanExporter()
beforeAll(() => {
  context.setGlobalContextManager(new AsyncLocalStorageContextManager().enable())
  propagation.setGlobalPropagator(new W3CTraceContextPropagator())
  trace.setGlobalTracerProvider(
    new TracerProvider({ spanProcessors: [new SimpleSpanProcessor({ exporter })] }),
  )
})
afterEach(() => exporter.reset())

const span = (name: string) => exporter.getFinishedSpans().find((one) => one.name === name)!

test('the request, the payment and the job are one trace', async () => {
  const adapter = memoryQueue()
  const app = await createTestApp({ ...options, plugins: [otel(), queues({ adapter })] })
  expect((await app.request('/orders/42/pay', { method: 'POST' })).status).toBe(202)
  await adapter.idle()

  const names = ['POST /orders/:order/pay', 'charge card', 'send receipts', 'process receipts']
  const traces = names.map((name) => span(name).spanContext().traceId)
  expect(new Set(traces).size).toBe(1)
  await app.close()
})

test('a payment that fails is an error in the trace', async () => {
  const app = await createTestApp(options)
  expect((await app.request('/orders/declined/pay', { method: 'POST' })).status).toBe(500)
  expect(span('POST /orders/:order/pay').attributes).toMatchObject({
    'http.route': '/orders/:order/pay',
    'http.response.status_code': 500,
    'error.type': 'Error',
  })
  await app.close()
})
```

## examples/opentelemetry/telemetry.ts

```ts
import { NodeSDK } from '@opentelemetry/sdk-node'

// Where the spans go is read from the environment: OTEL_EXPORTER_OTLP_ENDPOINT for a collector,
// http://localhost:4318 without it, or OTEL_TRACES_EXPORTER=console to see them here.
const sdk = new NodeSDK({ serviceName: 'shop' })
sdk.start()

// Once the server has closed nothing is left to run, and what was not sent yet is sent.
process.once('beforeExit', () => {
  sdk.shutdown().catch((error) => console.error('Telemetry was not sent', error))
})
```
