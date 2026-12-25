<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { buildLocalOrderView, formatRubles, LIFECYCLE_STEPS } from './orderEngine'
import type { OrderItem, OrderView, RawOrderData, ScenarioKey } from './types'

const FALLBACK_RAW: RawOrderData = {
  number: '853933',
  paymentStatus: 'unpaid',
  processedCount: 9,
  totalCount: 10,
  currency: 'RUB',
  totalKopecks: 13178600,
  payer: {
    name: 'ООО Учебный покупатель',
    inn: '0000000000',
    kpp: '000000000',
    address: 'Учебный адрес, дом 0',
    email: 'buyer@example.com',
    isFictional: true,
    note: 'Вымышленные учебные реквизиты. Не для реальных платежей.',
  },
  invoice: {
    number: 'DEMO-853933',
    filename: 'invoice-demo.pdf',
    url: './materials/invoice-demo.pdf',
    isTraining: true,
    note: 'Учебный счёт. Не для реальных платежей.',
  },
  items: [
    {
      id: 1,
      clientName: 'Труба НПВХ для наружной канализации SN4 Ду110, 3 м',
      supplierName: 'Труба ПВХ Sinikon DN110×3,2 SN4, 3000 мм',
      supplierSku: 'DEMO-001',
      quantity: 8,
      unit: 'шт.',
      unitPriceKopecks: 203800,
      lineTotalKopecks: 1630400,
      shippingEta: '2-3 рабочих дня после оплаты',
      status: 'matched',
    },
    {
      id: 2,
      clientName: 'Труба НПВХ SN4 Ду110, 2 м',
      supplierName: 'Труба ПВХ для наружной канализации DN110 SN4, 2000 мм',
      supplierSku: 'DEMO-002',
      quantity: 32,
      unit: 'шт.',
      unitPriceKopecks: 90500,
      lineTotalKopecks: 2896000,
      shippingEta: '2-3 рабочих дня после оплаты',
      status: 'matched',
    },
    {
      id: 3,
      clientName: 'Отвод DN110 45°',
      supplierName: 'Отвод ПВХ для наружной канализации DN110, 45°',
      supplierSku: 'DEMO-003',
      quantity: 12,
      unit: 'шт.',
      unitPriceKopecks: 41000,
      lineTotalKopecks: 492000,
      shippingEta: '2-3 рабочих дня после оплаты',
      status: 'matched',
    },
    {
      id: 4,
      clientName: 'Отвод DN110 87°',
      supplierName: 'Отвод ПВХ для наружной канализации DN110, 87°',
      supplierSku: 'DEMO-004',
      quantity: 10,
      unit: 'шт.',
      unitPriceKopecks: 45500,
      lineTotalKopecks: 455000,
      shippingEta: '2-3 рабочих дня после оплаты',
      status: 'matched',
    },
    {
      id: 5,
      clientName: 'Тройник DN110 45°',
      supplierName: 'Тройник ПВХ для наружной канализации DN110, 45°',
      supplierSku: 'DEMO-005',
      quantity: 6,
      unit: 'шт.',
      unitPriceKopecks: 98000,
      lineTotalKopecks: 588000,
      shippingEta: '2-3 рабочих дня после оплаты',
      status: 'matched',
    },
    {
      id: 6,
      clientName: 'Муфта DN110',
      supplierName: 'Муфта ПВХ соединительная для наружной канализации DN110',
      supplierSku: 'DEMO-006',
      quantity: 14,
      unit: 'шт.',
      unitPriceKopecks: 26500,
      lineTotalKopecks: 371000,
      shippingEta: '2-3 рабочих дня после оплаты',
      status: 'matched',
    },
    {
      id: 7,
      clientName: 'Заглушка DN110',
      supplierName: 'Заглушка ПВХ для наружной канализации DN110',
      supplierSku: 'DEMO-007',
      quantity: 8,
      unit: 'шт.',
      unitPriceKopecks: 19000,
      lineTotalKopecks: 152000,
      shippingEta: '2-3 рабочих дня после оплаты',
      status: 'matched',
    },
    {
      id: 8,
      clientName: 'Труба DN160, 3 м',
      supplierName: 'Труба ПВХ для наружной канализации DN160 SN4, 3000 мм',
      supplierSku: 'DEMO-008',
      quantity: 10,
      unit: 'шт.',
      unitPriceKopecks: 487000,
      lineTotalKopecks: 4870000,
      shippingEta: '5-7 рабочих дней после оплаты',
      status: 'matched',
    },
    {
      id: 9,
      clientName: 'Клапан обратный DN110',
      supplierName: 'Клапан обратный канализационный DN110',
      supplierSku: 'DEMO-009',
      quantity: 2,
      unit: 'шт.',
      unitPriceKopecks: 862100,
      lineTotalKopecks: 1724200,
      shippingEta: '5-7 рабочих дней после оплаты',
      status: 'matched',
    },
    {
      id: 10,
      clientName: 'Тройник DN160/110 45°',
      supplierName: null,
      supplierSku: null,
      quantity: 4,
      unit: 'шт.',
      unitPriceKopecks: null,
      lineTotalKopecks: null,
      shippingEta: null,
      status: 'pending',
    },
  ],
  processingNote:
    'Девять позиций подобраны, одна ожидает подбора. Статусы и их представление покупателю продумайте самостоятельно.',
}

const currentScenario = ref<ScenarioKey>('matching')
const rawSeed = ref<RawOrderData>(FALLBACK_RAW)
const apiConnected = ref<boolean>(false)
const buyerNote = ref<string>('')
const noteSavedFeedback = ref<boolean>(false)

const order = ref<OrderView>(buildLocalOrderView(FALLBACK_RAW, 'matching'))

const statusFilter = ref<'all' | 'matched' | 'pending'>('all')
const searchQuery = ref<string>('')

async function loadOrder(scenario: ScenarioKey): Promise<void> {
  currentScenario.value = scenario
  statusFilter.value = 'all'

  try {
    const resp = await fetch(`/api/orders/853933?scenario=${scenario}`, {
      headers: { Accept: 'application/json' },
    })
    if (resp.ok && (resp.headers.get('content-type') || '').includes('application/json')) {
      const data = (await resp.json()) as OrderView
      order.value = data
      buyerNote.value = data.buyerNote || ''
      apiConnected.value = true
      return
    }
  } catch {
    // Fallback to static JSON / bundled seed
  }

  apiConnected.value = false
  const localSaved = window.localStorage.getItem('buyer_note_853933') || ''
  buyerNote.value = localSaved
  order.value = buildLocalOrderView(rawSeed.value, scenario, localSaved)
}

async function saveNote(): Promise<void> {
  const trimmed = buyerNote.value.trim()
  if (apiConnected.value) {
    try {
      const resp = await fetch('/api/orders/853933/comment', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ comment: trimmed }),
      })
      if (resp.ok) {
        noteSavedFeedback.value = true
        setTimeout(() => {
          noteSavedFeedback.value = false
        }, 2000)
        return
      }
    } catch {
      // Fall through to localStorage
    }
  }
  window.localStorage.setItem('buyer_note_853933', trimmed)
  noteSavedFeedback.value = true
  setTimeout(() => {
    noteSavedFeedback.value = false
  }, 2000)
}

onMounted(async () => {
  try {
    const staticResp = await fetch('./materials/order.json')
    if (staticResp.ok) {
      rawSeed.value = (await staticResp.json()) as RawOrderData
    }
  } catch {
    // Keep FALLBACK_RAW
  }
  await loadOrder('matching')
})

const currentStepIndex = computed(() =>
  LIFECYCLE_STEPS.findIndex((s) => s.key === order.value.orderStage),
)

const stageBadgeClass = computed(() => {
  switch (order.value.orderStage) {
    case 'completed':
      return 'badge badge--green'
    case 'awaiting_buyer':
      return 'badge badge--blue'
    case 'matching':
      return 'badge badge--amber'
    case 'fulfillment':
      return 'badge badge--green'
    default:
      return 'badge badge--stone'
  }
})

const paymentBadgeClass = computed(() => {
  switch (order.value.paymentStatus) {
    case 'paid':
      return 'badge badge--green'
    case 'unpaid':
      return 'badge badge--blue'
    case 'partial_unpaid':
      return 'badge badge--amber'
    default:
      return 'badge badge--stone'
  }
})

const invoiceHref = computed(() =>
  apiConnected.value ? '/api/orders/853933/invoice.pdf' : './materials/invoice-demo.pdf',
)

const pendingUnitsTotal = computed(() =>
  order.value.items
    .filter((i) => i.status !== 'matched')
    .reduce((acc, i) => acc + i.quantity, 0),
)

const filteredItems = computed<OrderItem[]>(() => {
  const q = searchQuery.value.trim().toLowerCase()
  return order.value.items.filter((it) => {
    if (statusFilter.value === 'matched' && it.status !== 'matched') return false
    if (statusFilter.value === 'pending' && it.status === 'matched') return false
    if (!q) return true
    return (
      it.clientName.toLowerCase().includes(q) ||
      (it.supplierName || '').toLowerCase().includes(q) ||
      (it.supplierSku || '').toLowerCase().includes(q)
    )
  })
})

function namesDiffer(item: OrderItem): boolean {
  if (!item.supplierName) return false
  return item.clientName.trim().toLowerCase() !== item.supplierName.trim().toLowerCase()
}

function downloadCsvReconciliation(): void {
  const headers = [
    '№',
    'Позиция в заявке клиента',
    'Предложение поставщика',
    'Артикул',
    'Кол-во',
    'Ед.',
    'Цена (руб.)',
    'Сумма (руб.)',
    'Срок отгрузки',
    'Статус',
  ]
  const rows = order.value.items.map((it) => [
    String(it.id),
    `"${it.clientName.replace(/"/g, '""')}"`,
    `"${(it.supplierName || 'Ожидает подбора').replace(/"/g, '""')}"`,
    it.supplierSku || '-',
    String(it.quantity),
    it.unit,
    it.unitPriceKopecks !== null ? (it.unitPriceKopecks / 100).toFixed(2) : 'В расчёте',
    it.lineTotalKopecks !== null ? (it.lineTotalKopecks / 100).toFixed(2) : 'В расчёте',
    `"${(it.shippingEta || 'После подбора').replace(/"/g, '""')}"`,
    it.status === 'matched' ? 'Подобрано' : 'В подборе',
  ])
  const csv = '\uFEFF' + [headers.join(';'), ...rows.map((r) => r.join(';'))].join('\r\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `zayavka-${order.value.number}-${order.value.orderStage}.csv`
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<template>
  <div>
    <!-- Prototype Lifecycle Scenario Bar -->
    <div class="demo-bar" role="region" aria-label="Демонстрация состояний прототипа">
      <div class="demo-bar__inner">
        <div class="demo-bar__label">
          <span>Демонстрация состояний заявки</span>
          <span class="demo-bar__mode">
            {{ apiConnected ? 'API: FastAPI + SQLite' : 'Автономный режим: JSON' }}
          </span>
        </div>
        <div class="demo-bar__tabs">
          <button
            v-for="step in LIFECYCLE_STEPS"
            :key="step.key"
            type="button"
            class="demo-tab"
            :class="{ 'demo-tab--active': currentScenario === step.key }"
            @click="loadOrder(step.key)"
          >
            {{ step.demoLabel }}
          </button>
        </div>
      </div>
    </div>

    <main class="portal-shell">
      <!-- Top Brand & Training Notice -->
      <header class="topbar">
        <div class="brand">
          <span class="brand__mark">КП</span>
          <div>
            <div class="brand__title">Кабинет покупателя · Отдел комплектации</div>
            <div class="brand__sub">Поставка инженерных систем и комплектующих по заявкам</div>
          </div>
        </div>
        <div class="training-pill">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="8" x2="12" y2="12" />
            <line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
          <span>Учебные данные и счёт · не для реальных платежей</span>
        </div>
      </header>

      <!-- Order Hero Title + Orthogonal Processing & Payment Badges -->
      <section class="order-header">
        <div>
          <div class="order-header__eyebrow">Входящая заявка покупателя</div>
          <h1 class="order-header__title">
            <span>Заявка <span class="mono">№{{ order.number }}</span></span>
          </h1>
          <div class="order-header__meta">
            Плательщик: <strong>{{ order.payer.name }}</strong> (ИНН
            <span class="mono">{{ order.payer.inn }}</span>) · Обновлено:
            <span class="tabular">{{ order.updatedAt }}</span>
          </div>
        </div>

        <div class="status-cluster">
          <span :class="stageBadgeClass" title="Статус обработки заявки">
            <span>Обработка: {{ order.stageLabel }}</span>
          </span>
          <span :class="paymentBadgeClass" title="Статус оплаты счёта">
            <span>Оплата: {{ order.paymentLabel }}</span>
          </span>
        </div>
      </section>

      <!-- Primary Bento: 1) Order Lifecycle & Action Required  2) Cost Summary & PDF Invoice -->
      <section class="bento-top">
        <!-- Lifecycle Card -->
        <div class="card">
          <div class="card__header">
            <span class="card__label">Этап обработки заявки</span>
            <span class="mono" style="font-size: 12.5px; color: var(--text-secondary)">
              Подобрано {{ order.processedCount }} из {{ order.totalCount }} поз.
            </span>
          </div>

          <div class="stepper" role="list" aria-label="Этапы выполнения заявки">
            <div
              v-for="(step, idx) in LIFECYCLE_STEPS"
              :key="step.key"
              role="listitem"
              class="step"
              :class="{
                'step--done': idx < currentStepIndex || order.orderStage === 'completed',
                'step--current': idx === currentStepIndex && order.orderStage !== 'completed',
              }"
            >
              <div class="step__top">
                <span class="step__num">
                  <template v-if="idx < currentStepIndex || order.orderStage === 'completed'">
                    <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6">
                      <polyline points="20 6 9 17 4 12" />
                    </svg>
                  </template>
                  <template v-else>{{ idx + 1 }}</template>
                </span>
              </div>
              <div class="step__name">{{ step.shortTitle }}</div>
            </div>
          </div>

          <p class="stage-summary">{{ order.stageSummary }}</p>

          <div
            class="action-callout"
            :class="{ 'action-callout--required': order.buyerActionRequired }"
          >
            <div class="action-callout__row">
              <span class="action-callout__tag">
                {{ order.buyerActionRequired ? 'Требуется ваше действие:' : 'Что делать сейчас:' }}
              </span>
              <span>{{ order.buyerActionText }}</span>
            </div>
            <div class="action-callout__row" style="color: var(--text-secondary)">
              <span class="action-callout__tag">Следующий шаг:</span>
              <span>{{ order.nextStepText }}</span>
            </div>
          </div>
        </div>

        <!-- Finance & Invoice Download Card -->
        <div class="card finance-card">
          <div>
            <div class="card__header">
              <span class="card__label">Расчёт стоимости и счёт</span>
              <span :class="paymentBadgeClass">{{ order.paymentLabel }}</span>
            </div>

            <div class="amount-block">
              <div class="amount-block__caption">
                <template v-if="order.processedCount === 0">
                  Стоимость рассчитывается отделом снабжения
                </template>
                <template v-else-if="order.isTotalPreliminary">
                  Предварительный итог по {{ order.processedCount }} из {{ order.totalCount }} позициям
                </template>
                <template v-else>
                  Итоговая сумма по всем {{ order.totalCount }} позициям
                </template>
              </div>
              <div class="amount-block__value">
                {{ order.processedCount > 0 ? formatRubles(order.totalKopecks) : 'На расчёте' }}
              </div>
              <div class="amount-block__tax">
                Без отдельного начисления НДС · счёт <span class="mono">{{ order.invoice.number }}</span>
              </div>
            </div>

            <div v-if="order.isTotalPreliminary && order.processedCount > 0" class="preliminary-notice">
              <strong>Сумма ещё изменится:</strong> в текущий итог и счёт
              <span class="mono">{{ order.invoice.number }}</span> включены только
              {{ order.processedCount }} подобранных позиций. Ещё {{ order.pendingCount }} поз.
              («Тройник DN160/110 45°», 4 шт.) находится в подборе — после получения цены от
              поставщика итоговая сумма заявки увеличится.
            </div>
            <div v-else-if="order.processedCount === 0" class="preliminary-notice">
              Инженер проверяет складские остатки и подбирает позиции поставщиков. Счёт станет
              доступен сразу после расчёта первых позиций.
            </div>
            <div v-else class="confirmed-notice">
              Все {{ order.totalCount }} позиций заявки расценены и включены в спецификацию. Сумма
              зафиксирована.
            </div>
          </div>

          <div>
            <div class="invoice-actions">
              <a
                v-if="order.invoiceAvailable"
                class="btn btn--primary"
                :href="invoiceHref"
                :download="order.invoice.filename"
              >
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                  <polyline points="7 10 12 15 17 10" />
                  <line x1="12" y1="15" x2="12" y2="3" />
                </svg>
                <span>Скачать счёт PDF ({{ order.invoice.number }})</span>
              </a>
              <span v-else class="btn btn--disabled">
                Счёт формируется (0 из {{ order.totalCount }} поз.)
              </span>

              <a
                class="btn btn--secondary"
                :href="invoiceHref"
                target="_blank"
                rel="noopener"
                title="Открыть учебный PDF-счёт в новой вкладке"
              >
                <span>Открыть PDF</span>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9">
                  <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
                  <polyline points="15 3 21 3 21 9" />
                  <line x1="10" y1="14" x2="21" y2="3" />
                </svg>
              </a>
            </div>
            <div class="invoice-meta">
              Файл <span class="mono">{{ order.invoice.filename }}</span> · {{ order.invoice.note }}
            </div>
          </div>
        </div>
      </section>

      <!-- Secondary Bento: Payer Requisites + Shipping Batches -->
      <section class="bento-mid">
        <div class="card">
          <div class="card__header">
            <span class="card__label">Реквизиты покупателя и плательщика</span>
            <span class="badge badge--stone">Из заявки №{{ order.number }}</span>
          </div>

          <div class="kv-grid">
            <div class="kv-item kv-item--wide">
              <div class="kv-item__key">Организация-плательщик</div>
              <div class="kv-item__val">{{ order.payer.name }}</div>
            </div>
            <div class="kv-item">
              <div class="kv-item__key">ИНН / КПП</div>
              <div class="kv-item__val mono">{{ order.payer.inn }} / {{ order.payer.kpp }}</div>
            </div>
            <div class="kv-item">
              <div class="kv-item__key">Почта для счетов и УПД</div>
              <div class="kv-item__val mono">{{ order.payer.email }}</div>
            </div>
            <div class="kv-item kv-item--wide">
              <div class="kv-item__key">Адрес покупателя</div>
              <div class="kv-item__val">{{ order.payer.address }}</div>
            </div>
          </div>

          <form class="buyer-note-box" @submit.prevent="saveNote">
            <input
              v-model="buyerNote"
              type="text"
              class="buyer-note-input"
              placeholder="Комментарий снабжению (например: отгрузить готовую партию первой)..."
              aria-label="Комментарий покупателя к заявке"
            />
            <button type="submit" class="btn btn--secondary" style="padding: 7px 13px">
              {{ noteSavedFeedback ? 'Сохранено' : 'Сохранить' }}
            </button>
          </form>
        </div>

        <div class="card">
          <div class="card__header">
            <span class="card__label">Сроки отгрузки по партиям</span>
            <span class="mono" style="font-size: 12px; color: var(--text-secondary)">
              После подтверждения оплаты
            </span>
          </div>

          <div class="batch-list">
            <div
              v-for="batch in order.shippingBatches"
              :key="batch.shippingEta"
              class="batch-item"
            >
              <div>
                <div class="batch-item__title">{{ batch.shippingEta }}</div>
                <div class="batch-item__sub tabular">
                  {{ batch.positionsCount }} поз. · {{ batch.unitsCount }} ед. товара
                </div>
              </div>
              <div class="batch-item__sum">{{ formatRubles(batch.subtotalKopecks) }}</div>
            </div>

            <div v-if="order.pendingCount > 0" class="batch-item batch-item--pending">
              <div>
                <div class="batch-item__title" style="color: var(--amber-text)">
                  Срок уточняется у поставщиков
                </div>
                <div class="batch-item__sub tabular">
                  {{ order.pendingCount }} поз. в подборе · {{ pendingUnitsTotal }} ед. товара
                </div>
              </div>
              <div class="batch-item__sum" style="color: var(--amber-text); font-size: 12.5px">
                В расчёте
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Positions Specification Table & Mobile Cards -->
      <section class="card positions-card" aria-label="Товарные позиции заявки">
        <div class="positions-toolbar">
          <div class="positions-toolbar__left">
            <button
              type="button"
              class="filter-pill"
              :class="{ 'filter-pill--active': statusFilter === 'all' }"
              @click="statusFilter = 'all'"
            >
              Все позиции · <span class="tabular">{{ order.totalCount }}</span>
            </button>
            <button
              type="button"
              class="filter-pill"
              :class="{ 'filter-pill--active': statusFilter === 'matched' }"
              @click="statusFilter = 'matched'"
            >
              Подобраны · <span class="tabular">{{ order.processedCount }}</span>
            </button>
            <button
              type="button"
              class="filter-pill"
              :class="{ 'filter-pill--active': statusFilter === 'pending' }"
              @click="statusFilter = 'pending'"
            >
              В подборе · <span class="tabular">{{ order.pendingCount }}</span>
            </button>
          </div>

          <div class="positions-toolbar__right">
            <input
              v-model="searchQuery"
              type="search"
              class="search-input"
              placeholder="Поиск по позиции или артикулу..."
              aria-label="Поиск по товарным позициям"
            />
            <button
              type="button"
              class="btn btn--secondary"
              style="padding: 6px 12px; font-size: 13px"
              @click="downloadCsvReconciliation"
            >
              Выгрузить CSV
            </button>
          </div>
        </div>

        <!-- Desktop Table -->
        <div class="spec-table-wrap">
          <table class="spec-table">
            <thead>
              <tr>
                <th>№</th>
                <th>Запрос клиента и подобранное предложение поставщика</th>
                <th class="num-col">Кол-во</th>
                <th class="num-col">Цена за ед.</th>
                <th class="num-col">Сумма</th>
                <th>Отгрузка</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in filteredItems"
                :key="item.id"
                class="spec-row"
                :class="{ 'spec-row--pending': item.status !== 'matched' }"
              >
                <td class="row-idx">{{ item.id }}</td>
                <td>
                  <div class="mapping-cell">
                    <div class="mapping-side">
                      <div class="mapping-side__caption">В вашей заявке</div>
                      <div class="mapping-side__name">{{ item.clientName }}</div>
                    </div>

                    <div class="mapping-arrow" aria-hidden="true">
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                        <line x1="5" y1="12" x2="19" y2="12" />
                        <polyline points="13 6 19 12 13 18" />
                      </svg>
                    </div>

                    <div class="mapping-side">
                      <div class="mapping-side__caption">Предложение поставщика</div>
                      <template v-if="item.status === 'matched' && item.supplierName">
                        <div class="mapping-side__name">{{ item.supplierName }}</div>
                        <div class="mapping-side__sub">
                          <span v-if="item.supplierSku" class="sku-tag">
                            Арт. {{ item.supplierSku }}
                          </span>
                          <span class="badge badge--green" style="padding: 1px 8px; font-size: 11px">
                            Подобрано
                          </span>
                          <span v-if="namesDiffer(item)" class="diff-tag">
                            Уточнено наименование по каталогу
                          </span>
                        </div>
                      </template>
                      <template v-else>
                        <div class="pending-placeholder">
                          Ожидает подбора аналога и подтверждения склада поставщика
                        </div>
                        <div class="mapping-side__sub">
                          <span class="badge badge--amber" style="padding: 1px 8px; font-size: 11px">
                            В подборе у снабжения
                          </span>
                        </div>
                      </template>
                    </div>
                  </div>
                </td>

                <td class="num-col mono" style="white-space: nowrap">
                  {{ item.quantity }} {{ item.unit }}
                </td>

                <td class="num-col mono" style="white-space: nowrap">
                  <template v-if="item.status === 'matched' && item.unitPriceKopecks !== null">
                    {{ formatRubles(item.unitPriceKopecks) }}
                  </template>
                  <template v-else>
                    <span style="color: var(--text-muted); font-family: var(--font-sans); font-size: 12.5px">
                      Уточняется
                    </span>
                  </template>
                </td>

                <td class="num-col" style="white-space: nowrap">
                  <template v-if="item.status === 'matched' && item.lineTotalKopecks !== null">
                    <strong class="mono">{{ formatRubles(item.lineTotalKopecks) }}</strong>
                  </template>
                  <template v-else>
                    <div class="price-pending-box">
                      <div class="price-pending-box__main">Расчёт после подбора</div>
                      <div class="price-pending-box__sub">не включено в счёт</div>
                    </div>
                  </template>
                </td>

                <td>
                  <div v-if="item.status === 'matched' && item.shippingEta" class="eta-text">
                    {{ item.shippingEta }}
                  </div>
                  <div v-else class="eta-text" style="color: var(--amber-text)">
                    Срок после подбора
                  </div>
                </td>
              </tr>

              <tr v-if="filteredItems.length === 0">
                <td colspan="6" style="text-align: center; padding: 32px; color: var(--text-secondary)">
                  По вашему фильтру позиции не найдены.
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Mobile Responsive Cards -->
        <div class="mobile-cards">
          <article
            v-for="item in filteredItems"
            :key="`m-${item.id}`"
            class="m-card"
            :class="{ 'm-card--pending': item.status !== 'matched' }"
          >
            <div class="m-card__top">
              <span class="mono" style="font-size: 12.5px; color: var(--text-secondary)">
                Позиция №{{ item.id }} · {{ item.quantity }} {{ item.unit }}
              </span>
              <span
                class="badge"
                :class="item.status === 'matched' ? 'badge--green' : 'badge--amber'"
              >
                {{ item.status === 'matched' ? 'Подобрано' : 'В подборе' }}
              </span>
            </div>

            <div class="m-card__block">
              <div class="mapping-side__caption">В вашей заявке</div>
              <div class="mapping-side__name">{{ item.clientName }}</div>
            </div>

            <div class="m-card__block m-card__block--supplier">
              <div class="mapping-side__caption">Предложение поставщика</div>
              <template v-if="item.status === 'matched' && item.supplierName">
                <div class="mapping-side__name">{{ item.supplierName }}</div>
                <div v-if="item.supplierSku" style="margin-top: 4px">
                  <span class="sku-tag">Арт. {{ item.supplierSku }}</span>
                </div>
              </template>
              <template v-else>
                <div class="pending-placeholder">
                  Ожидает подбора и расчёта цены у поставщика (не бесплатная позиция)
                </div>
              </template>
            </div>

            <div class="m-card__grid">
              <div>
                <div class="kv-item__key">Цена за {{ item.unit }}</div>
                <div class="kv-item__val mono">
                  {{
                    item.status === 'matched' && item.unitPriceKopecks !== null
                      ? formatRubles(item.unitPriceKopecks)
                      : 'После подбора'
                  }}
                </div>
              </div>
              <div>
                <div class="kv-item__key">Сумма по строке</div>
                <div class="kv-item__val mono">
                  {{
                    item.status === 'matched' && item.lineTotalKopecks !== null
                      ? formatRubles(item.lineTotalKopecks)
                      : 'Не включена в итог'
                  }}
                </div>
              </div>
              <div style="grid-column: 1 / -1">
                <div class="kv-item__key">Срок отгрузки</div>
                <div class="kv-item__val" style="font-weight: 400; font-size: 13px">
                  {{ item.shippingEta || 'Будет указан после подтверждения поставщика' }}
                </div>
              </div>
            </div>
          </article>
        </div>

        <!-- Reconciliation Footer -->
        <footer class="positions-footer">
          <div class="positions-footer__note">
            <template v-if="order.isTotalPreliminary && order.processedCount > 0">
              В сумму включены {{ order.processedCount }} из {{ order.totalCount }} позиций заявки.
              Оставшаяся позиция ({{ pendingUnitsTotal }} шт.) помечена как «В подборе» и будет
              добавлена в итоговый счёт после подтверждения поставщика.
            </template>
            <template v-else-if="order.processedCount === 0">
              Все {{ order.totalCount }} позиций переданы в отдел снабжения для расчёта.
            </template>
            <template v-else>
              Спецификация укомплектована полностью: учтены все {{ order.totalCount }} из
              {{ order.totalCount }} позиций.
            </template>
          </div>

          <div class="positions-footer__total">
            <span class="positions-footer__label">
              {{ order.isTotalPreliminary ? 'Итог по оценённым позициям:' : 'Итого к оплате:' }}
            </span>
            <span class="positions-footer__value">
              {{ order.processedCount > 0 ? formatRubles(order.totalKopecks) : 'На расчёте' }}
            </span>
          </div>
        </footer>
      </section>
    </main>
  </div>
</template>
