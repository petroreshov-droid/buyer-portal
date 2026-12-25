import type { OrderItem, OrderView, PaymentStatusKey, RawOrderData, ScenarioKey, ShippingBatch } from './types'

export const LIFECYCLE_STEPS: Array<{
  key: ScenarioKey
  shortTitle: string
  demoLabel: string
}> = [
  { key: 'received', shortTitle: 'Принята', demoLabel: '1. Принята (0/10)' },
  { key: 'matching', shortTitle: 'Подбор позиций', demoLabel: '2. В подборе (9/10 · данные ТЗ)' },
  { key: 'awaiting_buyer', shortTitle: 'Согласование и счёт', demoLabel: '3. КП готово (10/10)' },
  { key: 'fulfillment', shortTitle: 'Комплектация', demoLabel: '4. Оплачена · Склад' },
  { key: 'completed', shortTitle: 'Отгружена', demoLabel: '5. Отгружена' },
]

const SCENARIO_META: Record<
  ScenarioKey,
  {
    stageLabel: string
    stageSummary: string
    buyerActionRequired: boolean
    buyerActionText: string
    nextStepText: string
    paymentStatus: PaymentStatusKey
    paymentLabel: string
    updatedAt: string
  }
> = {
  received: {
    stageLabel: 'Заявка принята',
    stageSummary:
      'Заявка зарегистрирована в учётной системе и передана инженеру снабжения для проверки номенклатуры и подбора складских позиций.',
    buyerActionRequired: false,
    buyerActionText: 'Действий от вас не требуется. Инженер формирует коммерческое предложение.',
    nextStepText: 'Подбор аналогов поставщиков, расчёт цен и сроков отгрузки по 10 позициям.',
    paymentStatus: 'not_ready',
    paymentLabel: 'Счёт формируется',
    updatedAt: '25.12.2026, 10:15 МСК',
  },
  matching: {
    stageLabel: 'В подборе у снабжения (9 из 10)',
    stageSummary:
      'Подобраны и расценены 9 из 10 позиций на сумму 131 786,00 ₽. По оставшейся позиции №10 уточняем наличие и цену у поставщиков.',
    buyerActionRequired: false,
    buyerActionText:
      'Вы можете скачать предварительный счёт на 9 готовых позиций или дождаться расчёта последней позиции.',
    nextStepText:
      'Завершение подбора позиции №10 («Тройник DN160/110 45°», 4 шт.) и обновление итогового счёта.',
    paymentStatus: 'partial_unpaid',
    paymentLabel: 'Счёт на 9 из 10 поз. · Не оплачен',
    updatedAt: '25.12.2026, 14:40 МСК',
  },
  awaiting_buyer: {
    stageLabel: 'Предложение готово · Ждёт подтверждения',
    stageSummary:
      'Все 10 из 10 позиций подобраны и зарезервированы под вашу заявку. Проверьте предложенные позиции поставщика и оплатите счёт.',
    buyerActionRequired: true,
    buyerActionText:
      'Проверьте соответствие подобранных позиций и передайте счёт в оплату для запуска отгрузки.',
    nextStepText: 'После поступления оплаты фиксируем резерв и передаём заказ на комплектацию.',
    paymentStatus: 'unpaid',
    paymentLabel: 'Счёт выставлен · Ожидает оплаты',
    updatedAt: '25.12.2026, 16:05 МСК',
  },
  fulfillment: {
    stageLabel: 'В комплектации на складе',
    stageSummary:
      'Оплата подтверждена. Склад комплектует первую партию (2-3 раб. дня), заказные позиции перемещаются на склад отгрузки (5-7 раб. дней).',
    buyerActionRequired: false,
    buyerActionText:
      'Оплата получена, действий не требуется. Уведомим о готовности первой партии к отгрузке.',
    nextStepText: 'Передача укомплектованных позиций в доставку и выпуск отгрузочных документов (УПД).',
    paymentStatus: 'paid',
    paymentLabel: 'Оплачен по безналичному расчёту',
    updatedAt: '26.12.2026, 11:20 МСК',
  },
  completed: {
    stageLabel: 'Отгружена покупателю',
    stageSummary:
      'Все 10 позиций укомплектованы и переданы покупателю. Счёт и спецификация доступны в карточке заявки.',
    buyerActionRequired: false,
    buyerActionText: 'Заказ выполнен. Документы доступны для скачивания.',
    nextStepText: 'Все этапы по заявке №853933 завершены.',
    paymentStatus: 'paid',
    paymentLabel: 'Оплачен · Закрывающие документы готовы',
    updatedAt: '29.12.2026, 15:10 МСК',
  },
}

const ITEM_10_MATCHED: Partial<OrderItem> = {
  supplierName: 'Тройник ПВХ косой переходной DN160×110, 45° SN4',
  supplierSku: 'DEMO-010',
  unitPriceKopecks: 114500,
  lineTotalKopecks: 458000,
  shippingEta: '5-7 рабочих дней после оплаты',
  status: 'matched',
}

export function buildLocalOrderView(
  raw: RawOrderData,
  scenario: ScenarioKey,
  buyerNote = '',
): OrderView {
  const items: OrderItem[] = raw.items.map((it) => ({ ...it }))

  if (scenario === 'received') {
    for (const it of items) {
      it.supplierName = null
      it.supplierSku = null
      it.unitPriceKopecks = null
      it.lineTotalKopecks = null
      it.shippingEta = null
      it.status = 'pending'
    }
  } else if (scenario === 'awaiting_buyer' || scenario === 'fulfillment' || scenario === 'completed') {
    for (const it of items) {
      if (it.id === 10) {
        Object.assign(it, ITEM_10_MATCHED)
      }
    }
  }

  const matched = items.filter((i) => i.status === 'matched' && i.lineTotalKopecks !== null)
  const pending = items.filter((i) => i.status !== 'matched')
  const totalKopecks = matched.reduce((acc, i) => acc + (i.lineTotalKopecks ?? 0), 0)

  const batchMap = new Map<string, ShippingBatch>()
  for (const it of matched) {
    const eta = it.shippingEta || 'Уточняется'
    const existing = batchMap.get(eta) ?? {
      shippingEta: eta,
      positionsCount: 0,
      unitsCount: 0,
      subtotalKopecks: 0,
    }
    existing.positionsCount += 1
    existing.unitsCount += it.quantity
    existing.subtotalKopecks += it.lineTotalKopecks ?? 0
    batchMap.set(eta, existing)
  }

  const meta = SCENARIO_META[scenario]
  return {
    ...raw,
    items,
    processedCount: matched.length,
    pendingCount: pending.length,
    totalCount: items.length,
    totalKopecks,
    isTotalPreliminary: pending.length > 0,
    scenario,
    orderStage: scenario,
    stageLabel: meta.stageLabel,
    stageSummary: meta.stageSummary,
    buyerActionRequired: meta.buyerActionRequired,
    buyerActionText: meta.buyerActionText,
    nextStepText: meta.nextStepText,
    paymentStatus: meta.paymentStatus,
    paymentLabel: meta.paymentLabel,
    updatedAt: meta.updatedAt,
    invoiceAvailable: matched.length > 0,
    shippingBatches: Array.from(batchMap.values()),
    buyerNote,
  }
}

export function formatRubles(kopecks: number | null, withKopecks = true): string {
  if (kopecks === null || Number.isNaN(kopecks)) {
    return ''
  }
  const rub = kopecks / 100
  return new Intl.NumberFormat('ru-RU', {
    minimumFractionDigits: withKopecks ? 2 : 0,
    maximumFractionDigits: withKopecks ? 2 : 0,
  }).format(rub) + ' ₽'
}
