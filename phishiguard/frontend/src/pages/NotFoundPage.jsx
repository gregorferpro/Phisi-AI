import { Link } from 'react-router-dom'
import { SearchX } from 'lucide-react'
import { Card, EmptyState } from '../components/ui'

export default function NotFoundPage() {
  return (
    <Card>
      <EmptyState
        icon={SearchX}
        title="Página no encontrada"
        description="La dirección no corresponde a ninguna sección de PhishiGuard."
        action={<Link to="/" className="btn-primary">Ir al Dashboard</Link>}
      />
    </Card>
  )
}
