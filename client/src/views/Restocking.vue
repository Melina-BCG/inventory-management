<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="budget-label">{{ t('restocking.budget') }}</div>
        <div class="budget-value">{{ formatCurrency(budget, currentCurrency) }}</div>
        <input
          type="range"
          class="budget-slider"
          min="0"
          :max="maxBudget"
          step="500"
          v-model.number="budget"
        />
        <p class="budget-hint">{{ t('restocking.budgetHint') }}</p>
      </div>

      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.selectedTotal') }}</div>
          <div class="stat-value">{{ formatCurrency(selectedTotal, currentCurrency) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatCurrency(remainingBudget, currentCurrency) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.itemsSelected', { count: selectedItems.length }) }}</div>
          <div class="stat-value">{{ selectedItems.length }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.longestLeadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: longestLeadTime }) }}</div>
        </div>
      </div>

      <div v-if="orderSuccess" class="success-banner">
        <span>{{ t('restocking.orderPlaced', { number: orderSuccess.order_number, days: orderSuccess.lead_time_days }) }}</span>
        <router-link to="/orders" class="banner-link">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="orderError" class="error">{{ orderError }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendedItems') }}</h3>
          <button
            class="place-order-btn"
            :disabled="selectedItems.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
        <div v-if="recommendedSkus.size === 0" class="no-items">{{ t('restocking.noItems') }}</div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.include') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in rankedItems"
                :key="item.item_sku"
                :class="{ 'not-recommended': !recommendedSkus.has(item.item_sku) }"
              >
                <td>
                  <input
                    type="checkbox"
                    :checked="isSelected(item.item_sku)"
                    :disabled="!recommendedSkus.has(item.item_sku)"
                    @change="toggleItem(item.item_sku)"
                  />
                </td>
                <td><strong>{{ item.item_sku }}</strong></td>
                <td>
                  {{ translateProductName(item.item_name) }}
                  <div v-if="!recommendedSkus.has(item.item_sku)" class="not-in-budget">
                    {{ t('restocking.notInBudget') }}
                  </div>
                </td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>{{ item.quantity }}</td>
                <td>{{ formatCurrency(item.unit_cost, currentCurrency) }}</td>
                <td><strong>{{ formatCurrency(item.lineTotal, currentCurrency) }}</strong></td>
                <td>{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    // NOTE: this view intentionally ignores the global FilterBar filters.
    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(0)
    const excludedSkus = ref(new Set())
    const submitting = ref(false)
    const orderSuccess = ref(null)
    const orderError = ref(null)

    // Quantity to order is the forecasted demand; line total derives from it.
    const items = computed(() =>
      forecasts.value.map(f => ({
        ...f,
        quantity: f.forecasted_demand,
        lineTotal: f.forecasted_demand * f.unit_cost
      }))
    )

    // Slider max = cost of buying everything, rounded UP to the slider step so
    // the full order is reachable at the far right.
    const maxBudget = computed(() => {
      const total = items.value.reduce((sum, i) => sum + i.lineTotal, 0)
      return Math.ceil(total / 500) * 500
    })

    // Priority: rising-demand items first, then largest absolute growth.
    const rankedItems = computed(() => {
      const growth = i => i.forecasted_demand - i.current_demand
      return [...items.value].sort((a, b) => {
        const aInc = a.trend === 'increasing' ? 1 : 0
        const bInc = b.trend === 'increasing' ? 1 : 0
        if (aInc !== bInc) return bInc - aInc
        return growth(b) - growth(a)
      })
    })

    // Greedy fill, not stop-at-first-miss: an item that does not fit is SKIPPED
    // and we keep walking, so cheaper lower-ranked items can still use the
    // leftover budget.
    const recommendedSkus = computed(() => {
      const skus = new Set()
      let remaining = budget.value
      for (const item of rankedItems.value) {
        if (item.lineTotal <= remaining) {
          skus.add(item.item_sku)
          remaining -= item.lineTotal
        }
      }
      return skus
    })

    // Unticking an item does NOT pull in the next-ranked one: the recommendation
    // depends only on the budget, which keeps it stable and predictable.
    const selectedItems = computed(() =>
      rankedItems.value.filter(
        i => recommendedSkus.value.has(i.item_sku) && !excludedSkus.value.has(i.item_sku)
      )
    )

    const selectedTotal = computed(() =>
      selectedItems.value.reduce((sum, i) => sum + i.lineTotal, 0)
    )
    const remainingBudget = computed(() => budget.value - selectedTotal.value)
    const longestLeadTime = computed(() =>
      selectedItems.value.reduce((max, i) => Math.max(max, i.lead_time_days), 0)
    )

    // A new budget yields a new recommendation, so earlier manual unticks no
    // longer apply and are discarded.
    watch(budget, () => {
      excludedSkus.value = new Set()
    })

    const isSelected = sku =>
      recommendedSkus.value.has(sku) && !excludedSkus.value.has(sku)

    const toggleItem = sku => {
      // Replace the Set so the ref triggers reactivity reliably.
      const next = new Set(excludedSkus.value)
      if (next.has(sku)) next.delete(sku)
      else next.add(sku)
      excludedSkus.value = next
    }

    const placeOrder = async () => {
      if (selectedItems.value.length === 0 || submitting.value) return
      submitting.value = true
      orderSuccess.value = null
      orderError.value = null
      try {
        const order = await api.createRestockingOrder({
          budget: budget.value,
          items: selectedItems.value.map(i => ({ sku: i.item_sku, quantity: i.quantity }))
        })
        orderSuccess.value = order
        excludedSkus.value = new Set()
      } catch (err) {
        const detail = err.response?.data?.detail
        orderError.value = t('restocking.orderFailed') + (detail ? ': ' + detail : '')
      } finally {
        submitting.value = false
      }
    }

    const loadForecasts = async () => {
      try {
        loading.value = true
        const data = await api.getDemandForecasts()
        // Pricing fields are required for budgeting. Without them the render throws
        // (formatCurrency(undefined)) and the page silently stays on "Loading...",
        // which is what a backend started before these fields existed produces.
        const unpriced = data.some(f => typeof f.unit_cost !== 'number' || typeof f.lead_time_days !== 'number')
        if (unpriced) {
          throw new Error('demand forecasts have no unit_cost/lead_time_days. Restart the backend server to load the latest data')
        }
        forecasts.value = data
        // Start at roughly half the max, snapped to the slider step.
        budget.value = Math.round(maxBudget.value / 2 / 500) * 500
      } catch (err) {
        error.value = 'Failed to load demand forecasts: ' + err.message
      } finally {
        loading.value = false
      }
    }

    onMounted(loadForecasts)

    return {
      t,
      currentCurrency,
      translateProductName,
      formatCurrency,
      loading,
      error,
      budget,
      maxBudget,
      rankedItems,
      recommendedSkus,
      selectedItems,
      selectedTotal,
      remainingBudget,
      longestLeadTime,
      submitting,
      orderSuccess,
      orderError,
      isSelected,
      toggleItem,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-label {
  font-size: 0.813rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.budget-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0.25rem 0 1rem;
}

.budget-slider {
  width: 100%;
  accent-color: #3b82f6;
}

.budget-hint {
  margin-top: 0.75rem;
  font-size: 0.875rem;
  color: #64748b;
}

.success-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}

.banner-link {
  color: #166534;
  font-weight: 600;
  text-decoration: underline;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.no-items {
  padding: 1rem 1.5rem;
  color: #64748b;
  font-size: 0.875rem;
}

/* Items that do not fit the budget are visually muted */
tr.not-recommended td {
  opacity: 0.5;
}

.not-in-budget {
  font-size: 0.75rem;
  color: #64748b;
  margin-top: 0.125rem;
}
</style>
