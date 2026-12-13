import { useRef, useState } from 'react'
import type { ChangeEvent, ClipboardEvent, SubmitEvent } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  createBug,
  getBug,
  updateBug,
  uploadBugScreenshot,
} from '../api/bugs'
import { resolveAssetUrl } from '../api/client'
import {
  addStoredProject,
  getStoredProjects,
  type BugDetail,
} from '../api/types'
import { ErrorMessage } from '../components/ErrorMessage'
import { useFetch } from '../hooks/useFetch'

export function BugFormPage() {
  const { id } = useParams()
  if (!id) return <BugForm />
  return <EditBug id={Number(id)} />
}

function EditBug({ id }: { id: number }) {
  const { data: bug, error, loading } = useFetch(() => getBug(id), [id])

  if (loading) return <p className="status-text">Cargando…</p>
  if (error || !bug) return <ErrorMessage message={error} />
  return <BugForm bug={bug} />
}

function BugForm({ bug }: { bug?: BugDetail }) {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const initialProject =
    bug?.project ?? searchParams.get('project') ?? 'E-Commerce Web'

  const [projects] = useState<string[]>(() =>
    addStoredProject(initialProject),
  )
  const [project, setProject] = useState(initialProject)
  const [title, setTitle] = useState(bug?.title ?? '')
  const [module, setModule] = useState(bug?.module ?? '')
  const [severity, setSeverity] = useState(bug ? String(bug.severity) : '3')
  const [description, setDescription] = useState(bug?.description ?? '')
  const [isResolved, setIsResolved] = useState(bug?.is_resolved ?? false)
  const [screenshotUrl, setScreenshotUrl] = useState<string | null>(
    bug?.screenshot_url ?? null,
  )
  const [uploadingImage, setUploadingImage] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const projectOptions = [...new Set([...getStoredProjects(), ...projects, project])]

  async function processScreenshotFile(file: File) {
    setError(null)
    setUploadingImage(true)
    try {
      const res = await uploadBugScreenshot(file)
      setScreenshotUrl(res.screenshot_url)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setUploadingImage(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    if (file) void processScreenshotFile(file)
  }

  function handlePaste(event: ClipboardEvent<HTMLFormElement>) {
    const items = event.clipboardData?.items
    if (!items) return
    for (const item of items) {
      if (item.type.startsWith('image/')) {
        const file = item.getAsFile()
        if (file) {
          event.preventDefault()
          void processScreenshotFile(file)
          break
        }
      }
    }
  }

  async function handleSubmit(event: SubmitEvent) {
    event.preventDefault()
    setError(null)
    addStoredProject(project)
    const payload = {
      title,
      project,
      module,
      severity: Number(severity),
      description,
      is_resolved: isResolved,
      screenshot_url: screenshotUrl,
    }
    try {
      if (bug) {
        await updateBug(bug.id, payload)
        navigate(`/bugs/${bug.id}`)
      } else {
        const created = await createBug(payload)
        navigate(`/bugs/${created.id}`)
      }
    } catch (e) {
      setError((e as Error).message)
    }
  }

  const previewSrc = resolveAssetUrl(screenshotUrl)

  return (
    <div className="page-card">
      <h1>{bug ? `Editar Bug #${bug.id}` : 'Reportar nuevo bug'}</h1>
      <form
        onSubmit={handleSubmit}
        onPaste={handlePaste}
        className="form-stack"
      >
        <label>
          Proyecto auditado
          <select
            value={project}
            onChange={(e) => setProject(e.target.value)}
          >
            {projectOptions.map((proj) => (
              <option key={proj} value={proj}>
                {proj}
              </option>
            ))}
          </select>
        </label>
        <label>
          Título de la incidencia
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Ej. Error 500 al confirmar carrito"
            required
          />
        </label>
        <label>
          Módulo del sistema
          <input
            value={module}
            onChange={(e) => setModule(e.target.value)}
            placeholder="Ej. Pagos, Autenticación, UI, Reportes"
            required
          />
        </label>
        <label>
          Nivel de severidad (1 = Baja, 5 = Crítica/Bloqueante)
          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
          >
            <option value="1">1 - Baja (Cosmético)</option>
            <option value="2">2 - Menor</option>
            <option value="3">3 - Media</option>
            <option value="4">4 - Alta</option>
            <option value="5">5 - Crítica / Bloqueante</option>
          </select>
        </label>
        <label>
          Descripción y pasos para reproducir
          <textarea
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describí qué ocurrió y cómo reproducir el fallo…"
            required
          />
        </label>

        <div className="screenshot-field">
          <span className="screenshot-field-label">
            Captura de pantalla (opcional · PNG, JPG, WEBP o GIF · máx. 5 MB)
          </span>
          <div className="screenshot-upload-box">
            <input
              ref={fileInputRef}
              type="file"
              accept="image/png,image/jpeg,image/webp,image/gif"
              onChange={handleFileChange}
              disabled={uploadingImage}
            />
            <span className="screenshot-hint">
              {uploadingImage
                ? 'Subiendo captura…'
                : 'Seleccioná una imagen o pegala directo con Ctrl + V'}
            </span>
          </div>

          {previewSrc && (
            <div className="screenshot-preview-card">
              <img
                src={previewSrc}
                alt="Vista previa de captura del bug"
                className="screenshot-preview-img"
              />
              <div className="screenshot-preview-actions">
                <a
                  href={previewSrc}
                  target="_blank"
                  rel="noreferrer"
                  className="btn-secondary"
                >
                  Abrir imagen completa
                </a>
                <button
                  type="button"
                  className="btn-danger"
                  onClick={() => setScreenshotUrl(null)}
                >
                  Quitar captura
                </button>
              </div>
            </div>
          )}
        </div>

        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={isResolved}
            onChange={(e) => setIsResolved(e.target.checked)}
          />
          Marcar incidencia como resuelta
        </label>

        <ErrorMessage message={error} />
        <div className="form-actions">
          <button
            type="submit"
            className="btn-primary"
            disabled={uploadingImage}
          >
            {uploadingImage ? 'Subiendo captura…' : 'Guardar'}
          </button>
          <Link
            to={bug ? `/bugs/${bug.id}` : '/bugs'}
            className="btn-secondary"
          >
            Volver
          </Link>
        </div>
      </form>
    </div>
  )
}
