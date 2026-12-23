// A separate loopback port lets tests run beside an existing interactive preview.
import { preview } from 'vite'
await preview({ root: 'apps/web', preview: { host: '127.0.0.1', port: 4173, strictPort: true } })
