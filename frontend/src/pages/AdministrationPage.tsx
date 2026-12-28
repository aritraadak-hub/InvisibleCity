import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Shield, UserPlus } from 'lucide-react'
import { api } from '@/services/api'
import { useAuth } from '@/hooks/useAuth'
import { Button, Card, CardContent, CardHeader, CardTitle, Input, Modal, Select } from '@/components/ui'
import { formatDateTime } from '@/lib/utils'

export function AdministrationPage() {
  const { hasPermission } = useAuth()
  const qc = useQueryClient()
  const [modalOpen, setModalOpen] = useState(false)
  const [form, setForm] = useState({
    email: '',
    full_name: '',
    password: '',
    role_name: 'Viewer',
    organization: 'Municipal Engineering Cell',
  })

  const canManage = hasPermission('admin:manage')
  const { data: users } = useQuery({
    queryKey: ['admin-users'],
    queryFn: api.getAdminUsers,
    enabled: canManage,
  })
  const { data: dbHealth } = useQuery({ queryKey: ['db-health'], queryFn: api.getDbHealth })

  const createUser = useMutation({
    mutationFn: () => api.createAdminUser(form),
    onSuccess: () => {
      setModalOpen(false)
      qc.invalidateQueries({ queryKey: ['admin-users'] })
    },
  })

  const updateUser = useMutation({
    mutationFn: ({ id, role_name, is_active }: { id: number; role_name: string; is_active?: boolean }) =>
      api.updateAdminUser(id, { role_name, is_active }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin-users'] }),
  })

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold tracking-tight">Administration &amp; RBAC</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Manage platform users, role permissions, and PostgreSQL / PostGIS health diagnostics
          </p>
        </div>
        {canManage && (
          <Button size="sm" onClick={() => setModalOpen(true)}>
            <UserPlus className="h-4 w-4" />
            Add User
          </Button>
        )}
      </div>

      {/* DB Health card (no credentials exposed) */}
      <Card>
        <CardHeader>
          <CardTitle>Database &amp; PostGIS Diagnostics</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
          <div>
            <div className="text-slate-400">Status</div>
            <div className="font-mono font-semibold text-cyan-500">{dbHealth?.status || '—'}</div>
          </div>
          <div>
            <div className="text-slate-400">Connection Mode</div>
            <div className="font-mono">{dbHealth?.connection_mode || '—'}</div>
          </div>
          <div>
            <div className="text-slate-400">TLS Required</div>
            <div className="font-mono">{dbHealth?.tls_required ? 'Yes (sslmode=require)' : 'No'}</div>
          </div>
          <div>
            <div className="text-slate-400">PostGIS Version</div>
            <div className="font-mono">{dbHealth?.postgis_version || 'Unavailable'}</div>
          </div>
        </CardContent>
      </Card>

      {!canManage ? (
        <Card>
          <CardContent className="p-8 text-center text-xs text-slate-400 flex flex-col items-center gap-2">
            <Shield className="h-6 w-6 text-slate-500" />
            Administrator role required to manage user accounts and RBAC assignments.
          </CardContent>
        </Card>
      ) : (
        <Card className="overflow-hidden">
          <CardHeader>
            <CardTitle>Registered Accounts ({users?.length ?? 0})</CardTitle>
          </CardHeader>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="bg-slate-100 dark:bg-slate-900 text-slate-500 uppercase text-[10px]">
                <tr>
                  <th className="px-4 py-3 text-left">Name</th>
                  <th className="px-4 py-3 text-left">Email</th>
                  <th className="px-4 py-3 text-left">Organization</th>
                  <th className="px-4 py-3 text-left">Role</th>
                  <th className="px-4 py-3 text-left">Last Login</th>
                  <th className="px-4 py-3 text-left">Active</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {users?.map((u) => (
                  <tr key={u.id}>
                    <td className="px-4 py-3 font-medium">{u.full_name}</td>
                    <td className="px-4 py-3 font-mono text-cyan-500">{u.email}</td>
                    <td className="px-4 py-3 text-slate-400">{u.organization}</td>
                    <td className="px-4 py-3">
                      <Select
                        className="h-7 text-[11px]"
                        value={u.role_name}
                        onChange={(e) => updateUser.mutate({ id: u.id, role_name: e.target.value })}
                      >
                        <option value="Administrator">Administrator</option>
                        <option value="Engineer">Engineer</option>
                        <option value="Data Analyst">Data Analyst</option>
                        <option value="Viewer">Viewer</option>
                      </Select>
                    </td>
                    <td className="px-4 py-3 text-slate-400">{formatDateTime(u.last_login_at)}</td>
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        checked={u.is_active}
                        onChange={(e) =>
                          updateUser.mutate({
                            id: u.id,
                            role_name: u.role_name,
                            is_active: e.target.checked,
                          })
                        }
                        className="accent-cyan-600"
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Create User Account">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            createUser.mutate()
          }}
          className="space-y-3 text-xs"
        >
          <Input
            required
            placeholder="Full Name"
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          />
          <Input
            required
            type="email"
            placeholder="Email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
          <Input
            required
            type="password"
            minLength={8}
            placeholder="Temporary Password (min 8 chars)"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
          />
          <Select
            className="w-full"
            value={form.role_name}
            onChange={(e) => setForm({ ...form, role_name: e.target.value })}
          >
            <option value="Viewer">Viewer</option>
            <option value="Data Analyst">Data Analyst</option>
            <option value="Engineer">Engineer</option>
            <option value="Administrator">Administrator</option>
          </Select>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create User</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
