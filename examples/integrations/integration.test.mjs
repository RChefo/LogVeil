import 'reflect-metadata'
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { PassThrough } from 'node:stream'
import express from 'express'
import Fastify from 'fastify'
import request from 'supertest'
import { NestFactory } from '@nestjs/core'
import { Controller, Module, Get } from '@nestjs/common'
import {
  expressMiddleware,
  fastifyHook,
  RequestInterceptor,
  pinoWriter,
  winstonWriter,
} from './adapters.mjs'

const expected = { event: 'request', method: 'GET', authorization: '[REDACTED]' }

test('Express middleware', async () => {
  const events = []
  const app = express()
  app.use(expressMiddleware((value) => events.push(value)))
  app.get('/', (_req, res) => res.send('done'))
  await request(app).get('/').set('Authorization', 'DEMO').expect(200)
  assert.deepEqual(events, [expected])
})
test('Fastify hook', async () => {
  const events = []
  const app = Fastify({ logger: false })
  app.addHook(
    'onRequest',
    fastifyHook((value) => events.push(value)),
  )
  app.get('/', async () => 'done')
  try {
    const res = await app.inject({ method: 'GET', url: '/', headers: { authorization: 'DEMO' } })
    assert.equal(res.statusCode, 200)
    assert.deepEqual(events, [expected])
  } finally {
    await app.close()
  }
})
test('NestJS global interceptor', async () => {
  class ExampleController {
    index() {
      return 'done'
    }
  }
  Controller()(ExampleController)
  Get()(
    ExampleController.prototype,
    'index',
    Object.getOwnPropertyDescriptor(ExampleController.prototype, 'index'),
  )
  class ExampleModule {}
  Module({ controllers: [ExampleController] })(ExampleModule)
  const events = []
  const app = await NestFactory.create(ExampleModule, { logger: false, abortOnError: false })
  try {
    app.useGlobalInterceptors(new RequestInterceptor((value) => events.push(value)))
    await app.init()
    await request(app.getHttpServer()).get('/').set('Authorization', 'DEMO').expect(200)
    assert.deepEqual(events, [expected])
  } finally {
    await app.close()
  }
})
for (const writer of [pinoWriter, winstonWriter]) {
  test(writer.name, async () => {
    const stream = new PassThrough()
    const write = writer(stream)
    const line = new Promise((resolve) => stream.once('data', resolve))
    write({ password: 'DEMO', ok: true })
    const output = (await line).toString()
    assert.deepEqual(JSON.parse(output).event, { password: '[REDACTED]', ok: true })
    assert.ok(!output.includes('DEMO'))
    assert.throws(() => write({ bad: undefined }), { code: 'RECORD' })
    assert.equal(stream.readableLength, 0)
  })
}
