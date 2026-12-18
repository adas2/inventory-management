<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" role="dialog" aria-modal="true" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">{{ t(mode === 'view' ? 'purchaseOrder.viewTitle' : 'purchaseOrder.createTitle') }}</h3>
            <button class="close-button" type="button" :aria-label="t('common.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <!-- Backlog item summary -->
            <div class="info-grid">
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.orderId') }}</div>
                <div class="info-value">{{ backlogItem.order_id }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.sku') }}</div>
                <div class="info-value">{{ backlogItem.item_sku }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.itemName') }}</div>
                <div class="info-value">{{ translateProductName(backlogItem.item_name) }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.shortage') }}</div>
                <div class="info-value">{{ shortage }} {{ t('purchaseOrder.units') }}</div>
              </div>
            </div>

            <!-- View mode -->
            <template v-if="mode === 'view'">
              <div v-if="loadingPO" class="loading">{{ t('purchaseOrder.loading') }}</div>
              <div v-else-if="loadError" class="error">{{ loadError }}</div>
              <div v-else-if="purchaseOrder" class="info-grid po-details">
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.poId') }}</div>
                  <div class="info-value">{{ purchaseOrder.id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.status') }}</div>
                  <div class="info-value"><span class="badge info">{{ purchaseOrder.status }}</span></div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.supplierName') }}</div>
                  <div class="info-value">{{ purchaseOrder.supplier_name }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.quantity') }}</div>
                  <div class="info-value">{{ purchaseOrder.quantity }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.unitCost') }}</div>
                  <div class="info-value">{{ formatCurrencyWithDecimals(purchaseOrder.unit_cost, currentCurrency, 2) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.total') }}</div>
                  <div class="info-value">{{ formatCurrencyWithDecimals(purchaseOrder.quantity * purchaseOrder.unit_cost, currentCurrency, 2) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.expectedDelivery') }}</div>
                  <div class="info-value">{{ formatDate(purchaseOrder.expected_delivery_date) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.createdDate') }}</div>
                  <div class="info-value">{{ formatDate(purchaseOrder.created_date) }}</div>
                </div>
                <div class="info-item full-row">
                  <div class="info-label">{{ t('purchaseOrder.notes') }}</div>
                  <div class="info-value">{{ purchaseOrder.notes || t('purchaseOrder.noNotes') }}</div>
                </div>
              </div>
            </template>

            <!-- Create mode -->
            <form v-else id="po-form" class="po-form" novalidate @submit.prevent="submit">
              <div class="form-field">
                <label for="po-supplier">{{ t('purchaseOrder.supplierName') }}</label>
                <input id="po-supplier" v-model="form.supplier_name" type="text" required :disabled="saving" />
                <div v-if="errors.supplier_name" class="field-error">{{ errors.supplier_name }}</div>
              </div>

              <div class="form-row">
                <div class="form-field">
                  <label for="po-quantity">{{ t('purchaseOrder.quantity') }}</label>
                  <input id="po-quantity" v-model="form.quantity" type="number" min="1" step="1" required :disabled="saving" />
                  <div v-if="errors.quantity" class="field-error">{{ errors.quantity }}</div>
                </div>
                <div class="form-field">
                  <label for="po-cost">{{ t('purchaseOrder.unitCost') }}</label>
                  <input id="po-cost" v-model="form.unit_cost" type="number" min="0" step="0.01" required :disabled="saving" />
                  <div v-if="errors.unit_cost" class="field-error">{{ errors.unit_cost }}</div>
                </div>
              </div>

              <div class="form-field">
                <label for="po-date">{{ t('purchaseOrder.expectedDelivery') }}</label>
                <input id="po-date" v-model="form.expected_delivery_date" type="date" required :disabled="saving" />
                <div v-if="errors.expected_delivery_date" class="field-error">{{ errors.expected_delivery_date }}</div>
              </div>

              <div class="form-field">
                <label for="po-notes">{{ t('purchaseOrder.notes') }}</label>
                <textarea id="po-notes" v-model="form.notes" rows="3" :disabled="saving"></textarea>
              </div>

              <div v-if="submitError" class="error">{{ submitError }}</div>
            </form>
          </div>

          <div class="modal-footer">
            <button class="btn-secondary" type="button" @click="close">{{ t('common.close') }}</button>
            <button
              v-if="mode === 'create'"
              class="btn-primary"
              type="submit"
              form="po-form"
              :disabled="saving"
            >
              {{ t(saving ? 'purchaseOrder.saving' : 'purchaseOrder.submit') }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
import { ref, reactive, computed, watch, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

// Formats a Date as YYYY-MM-DD in local time (toISOString would shift the day in some timezones)
const toDateInputValue = (date) => {
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export default {
  name: 'PurchaseOrderModal',
  props: {
    isOpen: { type: Boolean, default: false },
    backlogItem: { type: Object, default: null },
    mode: { type: String, default: 'create' }
  },
  emits: ['close', 'po-created'],
  setup(props, { emit }) {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    const saving = ref(false)
    const submitError = ref(null)
    const errors = reactive({})
    const form = reactive({
      supplier_name: '',
      quantity: 1,
      unit_cost: 0,
      expected_delivery_date: '',
      notes: ''
    })

    const purchaseOrder = ref(null)
    const loadingPO = ref(false)
    const loadError = ref(null)

    const shortage = computed(() => {
      if (!props.backlogItem) return 0
      return Math.max(props.backlogItem.quantity_needed - props.backlogItem.quantity_available, 0)
    })

    const resetForm = () => {
      const due = new Date()
      due.setDate(due.getDate() + 14) // default delivery: today + 14 days
      form.supplier_name = ''
      form.quantity = Math.max(shortage.value, 1)
      form.unit_cost = 0
      form.expected_delivery_date = toDateInputValue(due)
      form.notes = ''
      Object.keys(errors).forEach(k => delete errors[k])
      submitError.value = null
      saving.value = false
    }

    const loadPO = async () => {
      purchaseOrder.value = null
      loadError.value = null
      loadingPO.value = true
      const requestedId = props.backlogItem.id
      try {
        const po = await api.getPurchaseOrderByBacklogItem(requestedId)
        // Ignore a stale response if the modal was closed or switched to another item meanwhile
        if (props.backlogItem && props.backlogItem.id === requestedId) purchaseOrder.value = po
      } catch (err) {
        loadError.value = err.response?.data?.detail || t('purchaseOrder.loadError')
      } finally {
        loadingPO.value = false
      }
    }

    const validate = () => {
      Object.keys(errors).forEach(k => delete errors[k])
      if (!String(form.supplier_name).trim()) errors.supplier_name = t('purchaseOrder.validation.supplierRequired')
      const qty = Number(form.quantity)
      if (form.quantity === '' || !Number.isInteger(qty) || qty < 1) errors.quantity = t('purchaseOrder.validation.quantityInvalid')
      const cost = Number(form.unit_cost)
      if (form.unit_cost === '' || !Number.isFinite(cost) || cost < 0) errors.unit_cost = t('purchaseOrder.validation.unitCostInvalid')
      if (!form.expected_delivery_date || isNaN(new Date(form.expected_delivery_date).getTime())) {
        errors.expected_delivery_date = t('purchaseOrder.validation.dateRequired')
      }
      return Object.keys(errors).length === 0
    }

    const submit = async () => {
      if (saving.value || !validate()) return
      saving.value = true
      submitError.value = null
      try {
        const notes = form.notes.trim()
        const po = await api.createPurchaseOrder({
          backlog_item_id: props.backlogItem.id,
          supplier_name: form.supplier_name.trim(),
          quantity: Number(form.quantity),
          unit_cost: Number(form.unit_cost),
          expected_delivery_date: form.expected_delivery_date,
          ...(notes ? { notes } : {})
        })
        emit('po-created', po)
      } catch (err) {
        // Backend sends a string `detail` for 400/404; 422 sends an array, so fall back to a generic message
        const detail = err.response?.data?.detail
        submitError.value = typeof detail === 'string' ? detail : t('purchaseOrder.createError')
      } finally {
        saving.value = false
      }
    }

    const close = () => emit('close')

    const formatDate = (value) => {
      if (!value) return '-'
      const date = new Date(value)
      if (isNaN(date.getTime())) return value
      // Date-only strings ('YYYY-MM-DD') parse as UTC midnight, so format them in UTC too;
      // otherwise timezones west of UTC show the previous day.
      const isDateOnly = /^\d{4}-\d{2}-\d{2}$/.test(value)
      return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric', month: 'short', day: 'numeric',
        ...(isDateOnly ? { timeZone: 'UTC' } : {})
      })
    }

    const onKeydown = (e) => {
      if (e.key === 'Escape') close()
    }

    // On open: reset the form (create) or fetch the PO (view); Escape listener only while open
    watch(
      () => [props.isOpen, props.mode, props.backlogItem && props.backlogItem.id],
      ([open]) => {
        if (open && props.backlogItem) {
          window.addEventListener('keydown', onKeydown)
          if (props.mode === 'view') loadPO()
          else resetForm()
        } else {
          window.removeEventListener('keydown', onKeydown)
        }
      },
      { immediate: true }
    )

    onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))

    return {
      t,
      currentCurrency,
      translateProductName,
      formatCurrencyWithDecimals,
      saving,
      submitError,
      errors,
      form,
      purchaseOrder,
      loadingPO,
      loadError,
      shortage,
      submit,
      close,
      formatDate
    }
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: var(--space-4);
}

.modal-container {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
  max-width: 640px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-6);
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: var(--color-text-muted);
  cursor: pointer;
  padding: var(--space-2);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  transition: all 0.15s ease;
}

.close-button:hover {
  background: #f1f5f9;
  color: var(--color-text);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-6);
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.po-details {
  padding-top: var(--space-6);
  border-top: 1px solid var(--color-border);
  margin-bottom: 0;
}

.full-row {
  grid-column: 1 / -1;
}

.info-label {
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--color-text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: var(--space-1);
}

.info-value {
  font-size: var(--text-base);
  font-weight: 500;
  color: var(--color-text);
  word-break: break-word;
}

.po-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding-top: var(--space-6);
  border-top: 1px solid var(--color-border);
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-4);
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.form-field label {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text-secondary);
}

.form-field input,
.form-field textarea {
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-md);
  font-size: var(--text-base);
  font-family: inherit;
  color: var(--color-text);
  background: var(--color-surface);
}

.form-field input:focus,
.form-field textarea:focus {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px var(--color-primary-soft);
}

.field-error {
  font-size: var(--text-xs);
  color: var(--color-danger);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
  padding: var(--space-4) var(--space-6);
  border-top: 1px solid var(--color-border);
  background: var(--color-bg);
}

.btn-secondary,
.btn-primary {
  padding: var(--space-2) var(--space-5);
  border-radius: var(--radius-md);
  font-weight: 500;
  font-size: var(--text-base);
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-secondary {
  background: #f1f5f9;
  border: 1px solid var(--color-border);
  color: var(--color-text-secondary);
}

.btn-secondary:hover {
  background: var(--color-border);
  border-color: var(--color-border-strong);
}

.btn-primary {
  background: var(--color-primary);
  border: 1px solid var(--color-primary);
  color: #fff;
}

.btn-primary:hover:not(:disabled) {
  background: #1d4ed8;
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}
</style>
