import assert from 'node:assert/strict'
import { createRedactor } from '@rchefo/logveil'
import 'reflect-metadata'
import { NestFactory } from '@nestjs/core'
import { Controller, Module, Get } from '@nestjs/common'
import request from 'supertest'
const redact = createRedactor({ mode: 'strict' })

const events = []
function capture(req) {
  try {
    events.push(redact({ method: req.method, authorization: req.headers.authorization ?? null }))
  } catch {
    // Drop invalid events without logging request data.
  }
}
class Endpoint {
  index() {
    return 'ok'
  }
}
Controller()(Endpoint)
Get()(Endpoint.prototype, 'index', Object.getOwnPropertyDescriptor(Endpoint.prototype, 'index'))
class Root {}
Module({ controllers: [Endpoint] })(Root)
const app = await NestFactory.create(Root, { logger: false, abortOnError: false })
try {
  app.useGlobalInterceptors({
    intercept(context, next) {
      capture(context.switchToHttp().getRequest())
      return next.handle()
    },
  })
  await app.init()
  await request(app.getHttpServer()).get('/').set('Authorization', 'DEMO').expect(200)
} finally {
  await app.close()
}
assert.deepEqual(events, [{ method: 'GET', authorization: '[REDACTED]' }])
