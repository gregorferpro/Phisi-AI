import { useState } from 'react'
import { api, getErrorMessage } from '../services/api'
import { Alert, Modal } from './ui'

export default function ConfirmDeleteModal({ analysis, onClose, onDeleted }) {
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState(null)

  const confirm = async () => {
    setDeleting(true)
    setError(null)
    try {
      await api.deleteAnalysis(analysis.id)
      onDeleted(analysis.id)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setDeleting(false)
    }
  }

  return (
    <Modal
      open={Boolean(analysis)}
      onClose={onClose}
      title="Eliminar análisis"
      footer={
        <>
          <button type="button" className="btn-secondary" onClick={onClose} disabled={deleting}>
            Cancelar
          </button>
          <button type="button" className="btn-danger" onClick={confirm} disabled={deleting}>
            {deleting ? 'Eliminando…' : 'Eliminar'}
          </button>
        </>
      }
    >
      <p className="text-sm text-slate-600 dark:text-slate-300">
        Se eliminará definitivamente el análisis <strong>#{analysis?.id}</strong>
        {analysis?.subject ? ` («${analysis.subject}»)` : ''} del historial.
      </p>
      {error && <Alert tone="error" className="mt-4">{error}</Alert>}
    </Modal>
  )
}
