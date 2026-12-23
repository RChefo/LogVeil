import { createRedactor } from '@rchefo/logveil'
const redact = createRedactor({ mode: 'strict', fields: ['internal_id'] })
console.log(redact({ username: 'RChefo', password: 'DEMO_PASSWORD', status: 200 }))
