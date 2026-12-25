export type ScenarioKey =
  | 'received'
  | 'matching'
  | 'awaiting_buyer'
  | 'fulfillment'
  | 'completed'

export type PaymentStatusKey =
  | 'not_ready'
  | 'partial_unpaid'
  | 'unpaid'
  | 'paid'

export interface PayerInfo {
  name: string
  inn: string
  kpp: string
  address: string
  email: string
  isFictional: boolean
  note: string
}

export interface InvoiceInfo {
  number: string
  filename: string
  url: string
  downloadUrl?: string
  isTraining: boolean
  note: string
}

export interface OrderItem {
  id: number
  clientName: string
  supplierName: string | null
  supplierSku: string | null
  quantity: number
  unit: string
  unitPriceKopecks: number | null
  lineTotalKopecks: number | null
  shippingEta: string | null
  status: 'matched' | 'pending'
}

export interface ShippingBatch {
  shippingEta: string
  positionsCount: number
  unitsCount: number
  subtotalKopecks: number
}

export interface RawOrderData {
  number: string
  paymentStatus: string
  processedCount: number
  totalCount: number
  currency: string
  totalKopecks: number
  payer: PayerInfo
  invoice: InvoiceInfo
  items: OrderItem[]
  processingNote: string
}

export interface OrderView extends RawOrderData {
  scenario: ScenarioKey
  orderStage: ScenarioKey
  stageLabel: string
  stageSummary: string
  buyerActionRequired: boolean
  buyerActionText: string
  nextStepText: string
  paymentStatus: PaymentStatusKey
  paymentLabel: string
  updatedAt: string
  pendingCount: number
  isTotalPreliminary: boolean
  invoiceAvailable: boolean
  shippingBatches: ShippingBatch[]
  buyerNote: string
}
