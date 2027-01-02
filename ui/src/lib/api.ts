// The app's API (dcm serve): each call answers what `dcm ... --json` does.
// A failure throws ApiError with the command's error code, hint and, for a
// merge, its conflicts.

import type { Action, ActionsInfo, BisectSaved, HandOffAhead, BackupJob, BackupResult, BackupSize, Branch, Change, Choice, CommitResult, Conflict, DiffFile, FileVersion, HandOff, Labels, ListKind, ListResult, Live, MergePreview, MergeResult, Move, NotionInfo, NotionProfile, NotionSong, NotionSync, Progress, Project, ProjectCheck, Settings, Shown, Status, Tags, Task, TaskOp, UndoPreview, UndoResult, UpdateInfo, Version, LiveSong, TrackChange, VersionTrack } from './types'

export class ApiError extends Error {
  code: string
  hint: string
  status: number
  conflicts: Conflict[]
  set: string
  suggestion: string
  constructor(status: number, e: Record<string, any>) {
    super(e?.message || `request failed (${status})`)
    this.status = status
    this.code = e?.code || 'error'
    this.hint = e?.hint || ''
    this.conflicts = e?.conflicts || []
    this.set = e?.set || ''
    this.suggestion = e?.suggestion || ''
    // The command line's words (`--force`, `dcm ...`, hints for agents) don't
    // fit the app: say what to do here instead.
    const own = APP_WORDS[this.code]?.(this)
    if (own) {
      this.message = own[0]
      this.hint = own[1]
    }
  }
}

const APP_WORDS: Record<string, (e: ApiError) => [string, string]> = {
  set_open_in_live: e => [
    e.set ? `“${e.set.replace(/\.als$/i, '')}” is open in Live.` : 'A set of this project is open in Live.',
    'Save it, then open another set in Live (File › New Live Set) and try again: Live would save over the files.',
  ],
  unsaved_changes: () => ['You have changes you haven’t saved as a version yet.', 'Save a version (or discard them) first.'],
  project_busy: () => ['DAW Commit is busy with this project.', 'Try again in a moment.'],
  on_older_version: () => ['You’re on an older version.', 'Go back to the latest version first (History).'],
  changes_parked_here: () => ['There are parked changes on this version.', 'Bring them back or discard them first (Changes).'],
  forbidden: () => ['This window is out of date.', 'Close it and open it again.'],
}

// The engine answers its API only with its token (X-DCM-Token). The plug-in
// or `dcm serve --open` gives it to the page after '#' in the address, which
// is never sent to a server; the page keeps it for this tab only.
const TOKEN_KEY = 'dcm-token'
let token = ''

/** Takes the engine's token from the address (#t=...), keeps it for this
 * tab and takes it out of the address; else the one kept before. */
export function takeToken(loc: Location = window.location, store: Storage = window.sessionStorage,
  hist: History = window.history): string {
  const m = /(?:^#|&)t=([^&]+)/.exec(loc.hash)
  if (m) {
    token = decodeURIComponent(m[1])
    try {
      store.setItem(TOKEN_KEY, token)
    } catch { /* (storage off: it lasts until the page reloads) */ }
    hist.replaceState(hist.state, '', loc.pathname + loc.search)
  } else {
    try {
      token = store.getItem(TOKEN_KEY) || ''
    } catch {
      token = ''
    }
  }
  return token
}

export type Fetch = typeof fetch

let fetcher: Fetch = (...a) => fetch(...a)

/** For tests: answer requests another way. */
export function setFetch(f: Fetch): void {
  fetcher = f
}

async function call<T>(method: 'GET' | 'POST' | 'PUT', path: string, params: Record<string, unknown> = {},
  signal?: AbortSignal): Promise<T> {
  let url = '/api/' + path
  const init: RequestInit = { method, headers: { 'X-DCM-Token': token }, ...(signal ? { signal } : {}) }
  if (method === 'GET') {
    const q = new URLSearchParams()
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined && v !== '' && v !== false) q.set(k, String(v))
    }
    const s = q.toString()
    if (s) url += '?' + s
  } else {
    init.headers = { 'X-DCM-Token': token, 'Content-Type': 'application/json' }
    init.body = JSON.stringify(params)
  }
  let res: Response
  try {
    res = await fetcher(url, init)
  } catch (e) {
    if (signal?.aborted) throw e // (asked to stop: not the engine's fault)
    throw new ApiError(0, { code: 'unreachable', message: 'Can’t reach DAW Commit’s engine.' })
  }
  let body: any
  try {
    body = await res.json()
  } catch {
    throw new ApiError(res.status, { code: 'error', message: `bad answer (${res.status})` })
  }
  if (!res.ok || !body?.ok) throw new ApiError(res.status, body?.error || {})
  return body.result as T
}

/** A version's audio file, as a blob the window can play (AIFF comes as WAV). */
async function audioBlob(project: string, ref: string, file: string, signal?: AbortSignal): Promise<Blob> {
  const q = new URLSearchParams({ project, ref, file })
  let res: Response
  try {
    res = await fetcher('/api/audio?' + q.toString(), { headers: { 'X-DCM-Token': token }, ...(signal ? { signal } : {}) })
  } catch (e) {
    if (signal?.aborted) throw e
    throw new ApiError(0, { code: 'unreachable', message: 'Can’t reach DAW Commit’s engine.' })
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new ApiError(res.status, body?.error || {})
  }
  return res.blob()
}

export const api = {
  audio: audioBlob,
  projects: () => call<{ projects: Project[] }>('GET', 'projects').then(r => r.projects),
  addProject: (path: string, init = false) =>
    call<{ projects: Project[] }>('POST', 'projects', { path, init }).then(r => r.projects),
  removeProject: (path: string) => call<{ projects: Project[] }>('POST', 'projects/remove', { path }).then(r => r.projects),
  live: (project: string) => call<Live>('GET', 'live', { project }),
  current: () => call<{ project: string }>('GET', 'current').then(r => r.project),
  /** The song Live has open: a listed project, or where Live's log says a new one is. */
  liveSong: () => call<LiveSong>('GET', 'current'),
  openApp: (tab = '') => call('POST', 'open-app', { tab }),

  status: (project: string) => call<Status>('GET', 'status', { project }),
  progress: (project: string) => call<Progress | null>('GET', 'progress', { project }),
  log: (project: string, opts: { n?: number; all?: boolean; branch?: string; tag?: string; search?: string;
    since?: string; until?: string; starred?: boolean } = {}) =>
    call<{ versions: Version[] }>('GET', 'log', { project, ...opts }).then(r => r.versions),
  /** dcm log with what it says alongside: how many versions aren't summarized
   * yet (a search, which reads only what's worked out, may miss them). */
  history: (project: string, opts: { n?: number; all?: boolean; search?: string } = {}, signal?: AbortSignal) =>
    call<{ versions: Version[]; unsummarized?: number }>('GET', 'log', { project, ...opts }, signal)
      .then(r => ({ versions: r.versions, unsummarized: r.unsummarized ?? 0 })),
  branches: (project: string) => call<{ branches: Branch[] }>('GET', 'branches', { project }).then(r => r.branches),
  diff: (project: string, from = '', to = '') =>
    call<{ files: DiffFile[] }>('GET', 'diff', { project, from, to }).then(r => r.files),
  mergePreview: (project: string, branch: string) => call<MergePreview>('GET', 'merge/preview', { project, branch }),
  undoPreview: (project: string, ref: string) => call<UndoPreview>('GET', 'undo/preview', { project, ref }),
  show: (project: string, ref: string) => call<Shown>('GET', 'show', { project, ref }),
  fileHistory: (project: string, file: string) =>
    call<{ file: string; history: FileVersion[] }>('GET', 'file-history', { project, file }).then(r => r.history),
  check: (project: string) => call<ProjectCheck>('GET', 'check', { project }),

  /** next: what to try next, the new version's first to-do. */
  commit: (project: string, message: string, details = '', paths: string[] = [], next = '') =>
    call<CommitResult>('POST', 'commit', { project, message, details, paths, next }),
  tags: (project: string) => call<Tags>('GET', 'tags', { project }),
  tag: (project: string, ref: string, name: string, remove = false) =>
    call<Labels>('POST', 'tag', { project, ref, name, remove }),
  /** Renames one tag on one version. */
  renameTag: (project: string, ref: string, name: string, to: string) =>
    call<Labels>('POST', 'tag', { project, ref, name, rename: to }),
  /** A change to the milestone or stage list every song shares (a rename renames it in every song). */
  changeList: (kind: ListKind, change: { op: 'add' | 'rename' | 'remove' | 'move' | 'color' | 'status' | 'reset';
    name?: string; to?: string; color?: string; pos?: number; status?: string | null }) =>
    call<ListResult>('POST', `lists/${kind}`, change),
  star: (project: string, ref: string, remove = false) => call<Labels>('POST', 'star', { project, ref, remove }),
  hide: (project: string, ref: string, remove = false) => call<Labels>('POST', 'hide', { project, ref, remove }),
  /** Files put back as they were in a version; Undo (undoDiscard) brings back what they were. */
  restore: (project: string, ref: string, paths: string[], force = false) =>
    call<{ version: string; restored: string[]; can_undo: boolean }>('POST', 'restore', { project, ref, paths, force }),
  tracks: (project: string, ref: string, set: string) =>
    call<{ version: string; set: string; tracks: VersionTrack[] }>('GET', 'tracks', { project, ref, set }),
  blame: (project: string, ref: string, set: string) =>
    call<{ version: string; set: string; tracks: TrackChange[] }>('GET', 'blame', { project, ref, set }).then(r => r.tracks),
  bring: (project: string, ref: string, set: string, track: string, keep_both = false, force = false) =>
    call<{ version: string; set: string; tracks: string[]; copy: boolean; samples: string[]; can_undo: boolean }>(
      'POST', 'bring', { project, ref, set, track, keep_both, force }),
  setNote: (project: string, ref: string, text: string) => call<Labels>('POST', 'note', { project, ref, text }),
  /** The song's tasks, the same on every branch and version. */
  tasks: (project: string) => call<{ tasks?: Task[] }>('GET', 'tasks', { project }).then(r => r?.tasks ?? []),
  /** add: arg is the text (stage: its stage, if any); done, undo, remove: arg
   * is the task's id; edit: its id, and the new text; move: its id, and its
   * new place (1 is the top); stage: its id, and the stage ("" for none). */
  task: (project: string, op: TaskOp, arg: string, text = '', stage = '') =>
    call<{ tasks: Task[]; task: Task | null }>('POST', 'task', { project, op, arg, text, ...(stage ? { stage } : {}) }),
  /** This engine's version. */
  version: () => call<{ version: string; platform: string; build?: string }>('GET', 'version'),
  /** A problem report to paste into a bug report: scrubbed, shown, never sent. */
  report: () => call<{ text: string }>('GET', 'report'),
  /** Whether a newer release is out (only when the check is turned on). */
  update: () => call<UpdateInfo>('GET', 'update'),
  /** Opens one of DAW Commit's own pages on GitHub in the browser. */
  openLink: (name: 'guide' | 'issue' | 'privacy' | 'release', section = '') => call('POST', 'open-link', { name, section }),
  /** The window's settings for this computer (not the song). */
  settings: () => call<Settings>('GET', 'settings'),
  saveSettings: (s: Partial<Settings>) => call<Settings>('PUT', 'settings', s),
  /** The song's information as a file in Downloads (docs/data-format.md). */
  saveData: (project: string, format: 'json' | 'csv' | 'markdown', table: 'versions' | 'tasks' = 'versions') =>
    call<{ written: string; format: string }>('POST', 'data/save', { project, format, table }),
  actions: (project: string) => call<ActionsInfo>('GET', 'actions', { project }),
  addAction: (project: string, a: { on: string[]; run?: string; webhook?: string; name?: string; all_projects?: boolean }) =>
    call<{ action: Action }>('POST', 'action', { project, op: 'add', ...a }),
  removeAction: (project: string, id: string) => call('POST', 'action', { project, op: 'remove', id }),
  testAction: (project: string, id: string) =>
    call<{ tested: string; ok: boolean; said: string }>('POST', 'action', { project, op: 'test', id }),
  notion: (project = '') => call<NotionInfo>('GET', 'notion', { project }),
  notionConnect: () => call<{ url: string }>('POST', 'notion/connect', {}),
  notionToken: (token: string) => call<{ connection: NotionInfo['connection'] }>('POST', 'notion/token', { token }),
  notionDisconnect: () => call('POST', 'notion/disconnect', {}),
  notionTemplate: (project: string, create = false, profile = '') =>
    call<{ found: boolean; made?: boolean; profile: string }>('POST', 'notion/template', { project, create, profile }),
  notionSongs: (project: string) => call<{ songs: NotionSong[]; suggested: string }>('GET', 'notion/songs', { project }),
  notionLink: (project: string, page: string, create = false, profile = '') =>
    call<{ link: NotionInfo['link']; sync: NotionSync }>('POST', 'notion/link', { project, page, create, profile }),
  notionUnlink: (project: string) => call('POST', 'notion/unlink', { project }),
  notionSync: (project: string) => call<NotionSync>('POST', 'notion/sync', { project }),
  notionSet: (project: string, s: { comments?: boolean; milestones?: boolean }) =>
    call('POST', 'notion/set', { project, ...s }),
  notionProfiles: () => call<{ profiles: NotionProfile[] }>('GET', 'notion/profiles'),
  notionSaveProfile: (profile: unknown) => call<{ profile: NotionProfile }>('POST', 'notion/profile', { profile }),
  notionDescribe: (db: string) =>
    call<{ databases: { title: string; props: Record<string, { type: string; options?: string[] }> }[] }>(
      'GET', 'notion/describe', { db }),
  newBranch: (project: string, name: string, from = '') =>
    call<{ op: string; head: string; move?: Move }>('POST', 'branch', { project, op: 'new', name, from }),
  archiveBranch: (project: string, name: string) => call('POST', 'branch', { project, op: 'archive', name }),
  switchTo: (project: string, branch: string, force = false) => call<Move>('POST', 'switch', { project, branch, force }),
  liveAction: (project: string, action: string, body: Record<string, unknown>) =>
    call<HandOff>('POST', 'live-action', { project, action, ...body }),
  liveActionState: (project: string, seen = false) =>
    call<HandOff | null>('GET', 'live-action', { project, seen: seen ? 1 : '' }),
  /** Where Find when it broke is (the engine keeps it while Live reopens the set). */
  bisect: (project: string) => call<BisectSaved | null>('GET', 'bisect', { project }),
  saveBisect: (project: string, state: BisectSaved | null) => call<BisectSaved | null>('PUT', 'bisect', { project, state }),
  liveActionAhead: (project: string, action: string, branch = '', ref = '') =>
    call<HandOffAhead>('GET', 'live-action/ahead', { project, action, branch, ref }),
  stopLiveAction: (project: string) => call<{ stopped: boolean }>('POST', 'live-action/stop', { project }),
  /** On an older version: it becomes the latest, as a new version. */
  keep: (project: string, message: string) => call<CommitResult>('POST', 'keep', { project, message }),
  goto: (project: string, ref: string, force = false) => call<Move>('POST', 'goto', { project, ref, force }),
  merge: (project: string, branch: string, opts: { message?: string; strategy?: string; resolve?: Record<string, Choice>; force?: boolean } = {}) =>
    call<MergeResult>('POST', 'merge', { project, branch, ...opts }),
  undo: (project: string, ref: string, opts: { message?: string; resolve?: Record<string, Choice>; force?: boolean } = {}) =>
    call<UndoResult>('POST', 'undo', { project, ref, ...opts }),
  bringParked: (project: string, place: string) => call('POST', 'parked', { project, op: 'bring', place }),
  discardParked: (project: string, place: string) => call('POST', 'parked', { project, op: 'discard', place }),
  restoreParked: (project: string, place: string) => call('POST', 'parked', { project, op: 'restore', place }),
  undoDiscard: (project: string) => call<{ undone: boolean; paths: string[] }>('POST', 'discard', { project, undo: true }),
  discard: (project: string, paths: string[] = [], force = false) =>
    call<{ discarded: Change[]; can_undo?: boolean }>('POST', 'discard', { project, paths, force }),
  /** Just the set: done when it answers. collect: a job copying in the background. */
  backup: (project: string, ref: string, collect: boolean) =>
    call<BackupResult | BackupJob>('POST', 'backup', { project, ref, collect }),
  backupSize: (project: string, ref: string) => call<BackupSize>('GET', 'backup/size', { project, ref }),
  backupJob: (project: string, seen = false) => call<BackupJob | null>('GET', 'backup/job', { project, seen }),
  stopBackup: (project: string) => call<{ stopped: boolean }>('POST', 'backup/stop', { project }),
  open: (project: string, path = '', absolute = '') => call('POST', 'open', { project, path, absolute }),
}
