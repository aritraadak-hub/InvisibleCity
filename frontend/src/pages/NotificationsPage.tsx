import { useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bell, CheckCheck } from 'lucide-react'
import { api } from '@/services/api'
import { Button, Card, CardContent } from '@/components/ui'
import { formatDateTime } from '@/lib/utils'

export function NotificationsPage() {
  const qc = useQueryClient()
  const navigate = useNavigate()
  const { data: items } = useQuery({ queryKey: ['notifications'], queryFn: api.getNotifications })

  const readOne = useMutation({
    mutationFn: (id: number) => api.markNotificationRead(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })
  const readAll = useMutation({
    mutationFn: api.markAllNotificationsRead,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold tracking-tight">Notifications Center</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Data quality alerts, excavation screening flags, and import notifications
          </p>
        </div>
        <Button size="sm" variant="outline" onClick={() => readAll.mutate()}>
          <CheckCheck className="h-4 w-4" />
          Mark All Read
        </Button>
      </div>

      <div className="space-y-2.5">
        {!items?.length ? (
          <Card>
            <CardContent className="p-8 text-center text-xs text-slate-400">
              No notifications recorded.
            </CardContent>
          </Card>
        ) : (
          items.map((n) => (
            <Card
              key={n.id}
              className={!n.is_read ? 'border-cyan-500/40 bg-cyan-500/5' : ''}
            >
              <CardContent className="p-4 flex items-start justify-between gap-4">
                <div className="flex items-start gap-3">
                  <Bell
                    className={`h-4 w-4 mt-0.5 shrink-0 ${
                      n.severity === 'critical'
                        ? 'text-red-500'
                        : n.severity === 'warning'
                        ? 'text-amber-500'
                        : 'text-cyan-500'
                    }`}
                  />
                  <div className="space-y-1 text-xs">
                    <div className="font-semibold">{n.title}</div>
                    <p className="text-slate-500 dark:text-slate-400">{n.message}</p>
                    <div className="text-[10px] font-mono text-slate-400">
                      {n.category} · {formatDateTime(n.created_at)}
                    </div>
                  </div>
                </div>
                <div className="flex gap-2 shrink-0">
                  {n.link_path && (
                    <Button size="sm" variant="ghost" onClick={() => navigate(n.link_path!)}>
                      Open →
                    </Button>
                  )}
                  {!n.is_read && (
                    <Button size="sm" variant="outline" onClick={() => readOne.mutate(n.id)}>
                      Mark Read
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  )
}
