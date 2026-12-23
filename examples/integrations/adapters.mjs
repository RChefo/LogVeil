import { createRedactor } from '@rchefo/logveil'
import pino from 'pino'
import winston from 'winston'

const redact = createRedactor({ mode: 'strict' })

// Never feed raw request objects, query strings or framework errors to the sink.
function event(request) {
  return {
    event: 'request',
    method: request.method,
    authorization: request.headers.authorization ?? null,
  }
}

function emit(request, write) {
  try {
    write(redact(event(request)))
  } catch {
    // Drop the event. A real service can increment a fixed counter here.
    return false
  }
  return true
}

export const expressMiddleware = (write) => (req, _res, next) => {
  emit(req, write)
  next()
}

// Supply {logger:false} to Fastify so the default request logger cannot run first.
export const fastifyHook = (write) => async (request) => {
  emit(request, write)
}

// Register with app.useGlobalInterceptors(new RequestInterceptor(write)).
export class RequestInterceptor {
  constructor(write) {
    this.write = write
  }
  intercept(context, next) {
    emit(context.switchToHttp().getRequest(), this.write)
    return next.handle()
  }
}

// Apply these wrappers at ingress, before transports and log-level formatting.
export function pinoWriter(stream) {
  const logger = pino({ base: null, timestamp: false }, stream)
  return (value) => logger.info({ event: redact(value) })
}

export function winstonWriter(stream) {
  const logger = winston.createLogger({
    format: winston.format.json(),
    transports: [new winston.transports.Stream({ stream })],
  })
  return (value) => logger.info('request', { event: redact(value) })
}
