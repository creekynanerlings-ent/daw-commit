// The app's state: the project shown, its status, history and branches, and
// what Live has open. Views read it; actions refresh what they changed.

import { api, ApiError } from './api'
import { bridge } from './bridge'
import { ink } from './colors'
import type { Appearance, TabName, BackupJob, Progress, ListItem, ListKind, ListResult, BackupResult, Branch, HandOff, HandOffAhead, Live, Move, NotionInfo, Parked, Project, Status, Task, TaskOp, UpdateInfo, Version } from './types'

/** What a file-rewriting action asks the engine when Live has the set open. */
export interface Handover {
  action: 'switch' | 'goto' | 'merge' | 'undo' | 'parked' | 'discard' | 'restore' | 'bring' | 'branch'
  body: Record<string, unknown>
}

export interface Asking {
  what: string
  set: string
  action: Handover['action']
  ahead?: HandOffAhead | null // what to warn about (the engine's look before it starts)
  answer: (yes: boolean) => void
}

/** Which button to choose when Live asks to save the set it closes for a
 * hand-off, and why, said for people. Live asks even when nothing was
 * edited (it re-saves its own data); either way the answer is the same. */
export function saveAdvice(action: Handover['action'] | string): { pick: 'save' | 'dont'; why: string } {
  switch (action) {
    case 'discard':
      return { pick: 'dont', why: 'You’re throwing those changes away, so there’s nothing to keep.' }
    case 'restore':
    case 'bring':
      return { pick: 'save', why: 'What the set is now is kept: Undo in the message brings it back. Nothing is lost.' }
    case 'merge':
      return { pick: 'save', why: 'Anything you changed since your last save is combined with the merge. Nothing is lost.' }
    case 'undo':
      return { pick: 'save', why: 'Anything you changed since your last save stays, next to what’s taken back. Nothing is lost.' }
    case 'switch':
    case 'goto':
      return { pick: 'save', why: 'Anything you changed since your last save is kept here and comes back when you return. Nothing is lost.' }
    default:
      return { pick: 'save', why: 'Anything you changed since your last save is kept. Nothing is lost.' }
  }
}

/** A yes-or-no question before something that can't be taken back. The app
 * asks it in its own dialog (ConfirmDialog.svelte): the browser's confirm()
 * does nothing in the plug-in's Mac window, where WebKit answers Cancel. */
export interface Confirm {
  title: string
  text: string
  yes: string // the button that goes ahead, e.g. "Discard"
  danger?: boolean // it throws something away
  answer: (yes: boolean) => void
}

const DEFAULT_MILESTONES: ListItem[] = ['Demo', 'Arrangement locked', 'Mix', 'Sent to label', 'Master', 'Released']
  .map(name => ({ name, color: '#a678ff' }))
const DEFAULT_STAGES: ListItem[] = [['Recording', '#ff9a76'], ['Editing', '#b7adc9'], ['Mixing', '#93b2ff'],
  ['Mastering', '#ff7ad9'], ['Admin', '#f2c46d']].map(([name, color]) => ({ name, color }))

export interface Toast {
  id: number
  kind: 'ok' | 'error' | 'info'
  text: string
  hint?: string
  /** A button in the message, e.g. Undo after a discard. */
  action?: { label: string; run: () => void }
}

const STORE_KEY = 'dcm.project'

function remembered(): string {
  try {
    return localStorage.getItem(STORE_KEY) || ''
  } catch {
    return ''
  }
}

function remember(path: string): void {
  try {
    localStorage.setItem(STORE_KEY, path)
  } catch {
    /* (a private window: the first project then) */
  }
}

/** The tabs' usual order: saving first. */
export const TAB_ORDER: readonly TabName[] = ['changes', 'tasks', 'branches', 'history']

export class AppState {
  projects = $state<Project[]>([])
  project = $state('') // its folder
  status = $state<Status | null>(null)
  versions = $state<Version[]>([]) // this branch's history, newest first
  allVersions = $state<Version[]>([]) // every branch's, for the tree in History
  tasks = $state<Task[]>([]) // the song's tasks, the same on every branch
  notion = $state<NotionInfo | null>(null) // Notion (optional): connected? the song linked?
  notionSyncing = $state(false)
  branches = $state<Branch[]>([])
  live = $state<Live>({ running: false })
  loading = $state(false)
  working = $state('') // what an action is doing ("" when idle)
  progress = $state<Progress | null>(null) // how far reading the song's files has got, while it takes a while
  private reads = 0 // the waits that follow progress (watchProgress)
  error = $state<ApiError | null>(null) // reaching the server, or the project
  reviving = $state(false) // the plugin is starting its engine again
  now = $state(new Date()) // (times like "5 min ago" are counted from this)
  handoff = $state<HandOff | null>(null) // Live closing and reopening the set for an action
  asking = $state<Asking | null>(null) // a question for the person (LiveHandOff.svelte)
  confirming = $state<Confirm | null>(null) // "are you sure?" (ConfirmDialog.svelte)
  backup = $state<BackupJob | null>(null) // a collect-all copy running in the engine
  toasts = $state<Toast[]>([])
  toastsHeld = $state(false) // the pointer or focus is on them: don't take any away
  /** The window's look, for this computer: the engine serves the page with
   * it already set on <html>, so it never flashes the wrong one. */
  appearance = $state<Appearance>(AppState.themeNow())
  /** Whether the computer itself is set to dark (for "Match my computer"). */
  systemDark = $state(AppState.systemDarkNow())
  /** The window is drawn dark now. */
  dark = $derived(this.appearance === 'dark' || (this.appearance === 'system' && this.systemDark))
  /** The milestone tags and task stages offered, in every song on this computer. */
  milestones = $state<ListItem[]>(DEFAULT_MILESTONES)
  stages = $state<ListItem[]>(DEFAULT_STAGES)
  saidLeftOut = new Set<string>() // (project + stage: Notion left it out, already said)
  /** The tab shown, and a version History should open at (from a task's
   * "added in" link). */
  tab = $state<TabName>('changes')
  tabOrder = $state<TabName[]>([...TAB_ORDER]) // the tabs, as you dragged them (kept for the computer)
  showVersion = $state('')
  checkUpdates = $state(false) // (look for a newer version: off unless turned on)
  update = $state<UpdateInfo | null>(null)
  updateDismissed = $state(false)
  jumped = false // (the tab was opened by a link: focus moves into it)
  private nextToast = 1
  private taskQueue: Promise<unknown> = Promise.resolve()
  private openWhenBackedUp = new Set<string>() // projects whose copy opens in Live when done
  private followingBackup = false

  current = $derived(this.projects.find(p => p.path === this.project))
  branch = $derived(this.status?.branch ?? '')

  async start(): Promise<void> {
    if (typeof window !== 'undefined' && window.matchMedia) {
      window.matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', e => (this.systemDark = e.matches))
    }
    void this.loadLists()
    await this.loadProjects()
    // The project whose set is open in Live comes first; else the last one.
    const open = await api.current().catch(() => '')
    const want = open || remembered()
    const pick = this.projects.find(p => p.path === want && !p.missing) ?? this.projects.find(p => !p.missing)
    if (pick) await this.open(pick.path)
  }

  async loadProjects(): Promise<void> {
    try {
      this.projects = await api.projects()
      this.error = null
    } catch (e) {
      this.error = e as ApiError
    }
  }

  async open(path: string): Promise<void> {
    this.project = path
    remember(path)
    this.status = null
    this.versions = []
    this.allVersions = []
    this.tasks = []
    this.branches = []
    this.backup = null
    this.notion = null
    await this.refresh()
    void this.syncNotion(true) // (a linked song: its tasks from Notion; nothing at all otherwise)
    if (bridge.present) await this.followHandOff() // (how an action that reopened the set went)
  }

  /** Waits for p, and meanwhile asks every second how far reading the
   * song's files has got (saving the first version of a big song, or seeing
   * its changes, can take minutes), so the window can say. */
  private async watchProgress<T>(p: Promise<T>): Promise<T> {
    const project = this.project
    this.reads++
    const timer = setInterval(() => {
      api.progress(project).then(r => { if (project === this.project) this.progress = r }, () => {})
    }, 1000)
    try {
      return await p
    } finally {
      clearInterval(timer)
      if (--this.reads === 0) this.progress = null
    }
  }

  /** Reads the project again: status, history, branches, Live. */
  async refresh(): Promise<void> {
    if (!this.project) return
    const p = this.project
    this.loading = true
    try {
      const [status, versions, all, branches, live, tasks] = await this.watchProgress(Promise.all([
        api.status(p), api.log(p, { n: 200 }), api.log(p, { n: 300, all: true }).catch(() => [] as Version[]),
        api.branches(p), api.live(p).catch(() => ({ running: false })), api.tasks(p).catch(() => [] as Task[]),
      ]))
      if (p !== this.project) return // (another was opened meanwhile)
      this.status = status
      this.versions = versions
      this.allVersions = all
      this.branches = branches
      this.live = live
      this.tasks = tasks
      this.error = null
    } catch (e) {
      this.failed(e)
    } finally {
      this.loading = false
    }
    void this.followBackup() // (one started before the window closed: its progress, or how it went)
  }

  /** Reads whether Notion is connected and the song linked; when it is (and
   * not quiet: always), sends what's waiting and reads its tasks back. */
  async syncNotion(quiet = false): Promise<void> {
    const p = this.project
    if (!p) return
    try {
      const n = await api.notion(p)
      if (p !== this.project) return
      this.notion = n
      if (!n.link || !n.connection.connected) return
      this.notionSyncing = true
      const r = await api.notionSync(p)
      if (p !== this.project) return
      this.tasks = await api.tasks(p).catch(() => this.tasks)
      this.notion = await api.notion(p)
      // A stage Notion left out (by this sync or the engine's own, after a change) is said once
      // while the window is open, even after a quiet sync; its tasks say "Not in Notion" as well.
      const lo = this.notion?.link?.stages_left_out ?? {}
      const out = Object.keys(lo).filter(s => !this.saidLeftOut.has(`${p}\n${s}`))
      out.forEach(s => this.saidLeftOut.add(`${p}\n${s}`))
      if (!quiet && r.error) this.toast('error', `Notion: ${r.error.message}`)
      else if (out.length)
        this.toast('error', `Notion left the stage ${out.map(s => `“${s}”`).join(', ')} out of Task Type: ${lo[out[0]]}. Those tasks have no Task Type there.`)
      else if (!quiet) this.toast('ok', r.added ? `Synced with Notion: ${r.added} new task${r.added === 1 ? '' : 's'}` : 'Synced with Notion')
    } catch (e) {
      if (!quiet) this.toast('error', `Notion: ${(e as Error).message}`)
    } finally {
      this.notionSyncing = false
    }
  }

  /** Starts copying a version with all its samples, in the engine: it goes
   * on when the dialog (or the plugin's window) closes; the banner follows. */
  async startBackup(ref: string, openAfter: boolean): Promise<void> {
    const p = this.project
    this.backup = (await api.backup(p, ref, true)) as BackupJob
    if (openAfter) this.openWhenBackedUp.add(p)
    else this.openWhenBackedUp.delete(p)
    void this.followBackup()
  }

  async stopBackup(): Promise<void> {
    await api.stopBackup(this.project).catch(() => {})
  }

  /** Follows the project's backup until it ends, then says how it went, once
   * (also after the page was closed and opened again). */
  async followBackup(): Promise<void> {
    if (this.followingBackup || !this.project) return
    this.followingBackup = true
    const p = this.project
    try {
      for (;;) {
        const j = await api.backupJob(p).catch(() => undefined)
        if (p !== this.project) return
        if (j === undefined) return // (the engine didn't answer: the next poll asks again)
        this.backup = j
        if (!j || j.state !== 'copying') break
        await new Promise(r => setTimeout(r, 500))
      }
      const j = this.backup
      this.backup = null
      if (!j) return
      await api.backupJob(p, true).catch(() => null)
      if (j.state === 'done' && j.result) {
        this.toast('ok', AppState.backupNote(j.result))
        if (this.openWhenBackedUp.delete(p)) await this.openBackup(j.result)
      } else {
        this.openWhenBackedUp.delete(p)
        this.toast(j.state === 'stopped' ? 'info' : 'error', j.message || 'The backup didn’t work')
      }
    } finally {
      this.followingBackup = false
    }
  }

  /** Opens a backup's set in Live. */
  async openBackup(r: BackupResult): Promise<void> {
    const f = r.files[0]
    if (!f) return
    if (r.kind === 'collect') return void (await api.open(this.project, '', f).catch(() => {}))
    const root = this.project.replace(/[\\/]+$/, '')
    await api.open(this.project, f.slice(root.length + 1).replace(/\\/g, '/')).catch(() => {})
  }

  static backupNote(r: BackupResult): string {
    if (r.kind === 'collect') return `Saved with all its samples in:\n${r.folder}`
    return `Saved in vc-backups:\n${r.files.map(f => f.split(/[\\/]/).pop()).join('\n')}`
  }

  /** Only the status and Live (and a hand-off or backup in progress): what
   * changes while you work. */
  async poll(): Promise<void> {
    if (!this.project || this.working) return
    if (this.handoff || bridge.present) await this.followHandOff()
    void this.followBackup()
    try {
      const [status, live] = await Promise.all([api.status(this.project), api.live(this.project)])
      this.status = status
      this.live = live
      this.error = null
    } catch (e) {
      this.failed(e)
    }
  }

  /** Keeps a failure to show. When the engine can't be reached and the page
   * runs in the plugin, the plugin starts it again (it stops after being
   * idle) and, once it answers, the project is read again. */
  private failed(e: unknown): void {
    const err = e as ApiError
    this.error = err
    if (err.code !== 'unreachable' || this.reviving || !bridge.present) return
    this.reviving = true
    void (async () => {
      try {
        if (!(await bridge.startEngine())) return
        for (let i = 0; i < 60; i++) {
          await new Promise(r => setTimeout(r, 500))
          if (await api.projects().then(() => true, () => false)) {
            this.error = null
            break
          }
        }
      } finally {
        this.reviving = false
      }
      if (!this.error) await this.refresh()
    })()
  }

  /** Runs an action, says how it went, and reads the project again. In the
   * plug-in, an action Live's open set blocks can be handed over: Live closes
   * the set, the engine does it, and Live opens the set again. */
  async act<T>(what: string, fn: () => Promise<T>, done?: (r: T) => string, handover?: Handover): Promise<T | undefined> {
    this.working = what
    try {
      const r = await this.watchProgress(fn())
      if (done) this.toast('ok', done(r))
      return r
    } catch (e) {
      const err = e as ApiError
      if (err.code === 'set_open_in_live' && handover && bridge.present) {
        await this.handOver(what, err.set || this.liveBlocks, handover)
        return undefined
      }
      if (err.code !== 'merge_conflict') this.toast('error', err.message, err.hint)
      throw err
    } finally {
      this.working = ''
      await this.refresh()
      void this.loadProjects() // (the list says where each project is at)
    }
  }

  /** Asks, then has the engine take the action through Live (livehandoff). */
  async handOver(what: string, set: string, h: Handover): Promise<void> {
    const name = set && set !== '?' ? set.replace(/\.als$/i, '') : 'the set'
    const b = h.body as { branch?: string; ref?: string }
    if (this.asking) return // (one question at a time: a second click waits for this one)
    const yes = await new Promise<boolean>(answer => {
      const q = { what, set: name, action: h.action, ahead: null, answer }
      this.asking = q
      // (the dialog shows at once; the engine's warnings fill in when it has read the set)
      void api.liveActionAhead(this.project, h.action, b.branch ?? '', b.ref ?? '').then(
        ahead => { if (this.asking?.answer === answer) this.asking = { ...q, ahead } }, () => {})
    })
    this.asking = null
    if (!yes) return
    try {
      const started = await api.liveAction(this.project, h.action, h.body)
      // (the engine names the set once its thread starts: until then, the one asked about)
      this.handoff = started.set ? started : { ...started, set: set && set !== '?' ? set : '' }
    } catch (e) {
      const err = e as ApiError
      this.toast('error', err.message, err.hint)
    }
  }

  /** Stops a hand-off still waiting for Live (Cancel in Live's save prompt). */
  async stopHandOff(): Promise<void> {
    await api.stopLiveAction(this.project).catch(() => {})
    // (the engine notices within half a second)
    for (let i = 0; i < 10 && this.handoff; i++) {
      await new Promise(r => setTimeout(r, 300))
      await this.followHandOff()
    }
  }

  /** Follows the project's hand-off; says how it went, once. */
  async followHandOff(): Promise<void> {
    if (!this.project) return
    const h = await api.liveActionState(this.project).catch(() => null)
    if (h && (h.state === 'closing' || h.state === 'working' || h.state === 'reopening')) {
      this.handoff = h
      return
    }
    this.handoff = null
    if (!h) return
    await api.liveActionState(this.project, true).catch(() => null)
    if (h.state === 'done' && h.action === 'discard' && h.result?.result?.can_undo) this.discarded('Discarded')
    else if (h.state === 'done' && h.action === 'restore') this.discarded('Restored from that version')
    else if (h.state === 'done' && h.action === 'bring') this.discarded('Brought the track back from that version')
    else if (h.state === 'done') this.toast('ok', AppState.handOffNote(h))
    else if (h.state === 'cancelled') this.toast('info', h.message)
    else this.toast('error', h.message || 'That didn’t work')
    if (h.state === 'done' && h.message) this.toast('info', h.message)
    await this.refresh()
  }

  static handOffNote(h: HandOff): string {
    const r = h.result?.result
    if ((h.action === 'switch' || h.action === 'goto') && r) return AppState.moveNote(r as Move)
    if (h.action === 'merge') return r?.action === 'up-to-date' ? 'Nothing new to merge' : 'Merged'
    if (h.action === 'undo') return 'Took that version back'
    if (h.action === 'discard') return h.result?.result?.undone ? 'Put back as it was' : 'Discarded'
    if (h.action === 'parked') return 'Done with the parked changes'
    return 'Done'
  }

  /** A saved tab order as the window uses it: known tabs once each, then the rest in the usual order. */
  static tabsIn(order: unknown): TabName[] {
    const seen: TabName[] = []
    for (const t of Array.isArray(order) ? order : [])
      if ((TAB_ORDER as readonly string[]).includes(t) && !seen.includes(t)) seen.push(t)
    return [...seen, ...TAB_ORDER.filter(t => !seen.includes(t))]
  }

  /** Puts the tabs in a new order and keeps it (back as it was if it can't be kept). */
  async setTabOrder(order: TabName[]): Promise<void> {
    const was = this.tabOrder
    this.tabOrder = AppState.tabsIn(order)
    try {
      await api.saveSettings({ tab_order: this.tabOrder })
    } catch (e) {
      this.tabOrder = was
      this.toast('error', (e as ApiError).message ?? 'The tab order couldn’t be kept')
    }
  }

  /** Moves a tab to place i (0 is first). */
  moveTab(t: TabName, i: number): Promise<void> {
    const rest = this.tabOrder.filter(x => x !== t)
    rest.splice(Math.max(0, Math.min(i, rest.length)), 0, t)
    return this.setTabOrder(rest)
  }

  static systemDarkNow(): boolean {
    return typeof window !== 'undefined' && !!window.matchMedia && !window.matchMedia('(prefers-color-scheme: light)').matches
  }

  /** The milestone and stage lists (kept for the computer), and whether
   * to look for a newer version (then it looks, once per window). */
  async loadLists(): Promise<void> {
    try {
      const s = await api.settings()
      if (s.milestones) this.milestones = s.milestones
      if (s.stages) this.stages = s.stages
      this.checkUpdates = s.check_updates === true
      if (s.tab_order) this.tabOrder = AppState.tabsIn(s.tab_order)
      if (this.checkUpdates) void this.lookForUpdate()
    } catch {
      /* (the usual ones meanwhile) */
    }
  }

  /** Turns the once-a-day check for a newer version on or off. */
  async setCheckUpdates(on: boolean): Promise<void> {
    this.checkUpdates = on
    try {
      await api.saveSettings({ check_updates: on })
    } catch (e) {
      this.checkUpdates = !on
      this.toast('error', (e as Error).message)
      return
    }
    if (on) void this.lookForUpdate()
    else this.update = null
  }

  async lookForUpdate(): Promise<void> {
    try {
      const u = await api.update()
      this.update = u.enabled ? u : null
    } catch {
      /* (no note: the check is never in the way) */
    }
  }

  /** Whether a tag is a milestone: a name on the milestones list (⋯ → Milestones…). */
  isMilestone(name: string): boolean {
    return this.milestones.some(m => m.name.toLowerCase() === name.toLowerCase())
  }

  /** The song's own tags (not milestones), the newest used first. */
  get songTags(): string[] {
    const out: string[] = []
    for (const v of this.allVersions.length ? this.allVersions : this.versions)
      for (const t of v.tags ?? [])
        if (!this.isMilestone(t) && !out.some(x => x.toLowerCase() === t.toLowerCase())) out.push(t)
    return out
  }

  /** The latest milestone on the way to where you are, and when that version was saved. */
  get latestMilestone(): { name: string; time: string } | null {
    for (const v of this.versions) {
      const m = (v.tags ?? []).find(t => this.isMilestone(t))
      if (m) return { name: m, time: v.time }
    }
    return null
  }

  /** A stage's or milestone's colour as drawn in this window ("" when it isn't in the list: grey). */
  colorOf(kind: ListKind, name?: string): string {
    if (!name) return ''
    const item = this[kind].find(x => x.name.toLowerCase() === name.toLowerCase())
    return item ? ink(item.color, this.dark) : ''
  }

  /** Changes the milestone or stage list. A rename or remove says what it did, with Undo. */
  async changeList(kind: ListKind, change: Parameters<typeof api.changeList>[1], quiet = false): Promise<ListResult | null> {
    const one = kind === 'milestones' ? 'milestone' : 'stage'
    try {
      const r = await api.changeList(kind, change)
      if (r[kind]) this[kind] = r[kind]!
      if (change.op === 'rename' && !quiet) {
        const n = (r.songs ?? []).reduce((a, s) => a + s.count, 0)
        const where = n ? ` (${n} ${kind === 'milestones' ? 'version' : 'task'}${n === 1 ? '' : 's'} in ${r.songs!.length} song${r.songs!.length === 1 ? '' : 's'})` : ''
        this.toast('ok', `Renamed “${change.name}” to “${change.to}”${where}`, '', {
          label: 'Undo', run: () => void this.changeList(kind, { op: 'rename', name: change.to, to: change.name }, true),
        })
        if (r.skipped?.length) {
          this.toast('error', `Not renamed in ${r.skipped.map(s => s.name).join(', ')}: ${r.skipped[0].why}`)
        }
        if (n) void this.refresh()
      } else if (change.op === 'remove' && r.removed && !quiet) {
        const gone = r.removed
        const at = change.pos ?? 0 // (where it was: Undo puts it back there)
        this.toast('ok', `Removed the ${one} “${gone.name}”`, kind === 'milestones'
          ? 'Versions with it keep their tag' : 'Tasks with it keep their stage', {
          label: 'Undo', run: () => void this.changeList(kind, { op: 'add', name: gone.name, color: gone.color, pos: at }, true)
            .then(() => gone.status !== undefined
              ? this.changeList(kind, { op: 'status', name: gone.name, status: gone.status }, true) : null),
        })
      }
      return r
    } catch (e) {
      this.toast('error', (e as Error).message)
      return null
    }
  }

  static themeNow(): Appearance {
    const t = typeof document === 'undefined' ? '' : document.documentElement.dataset.theme
    return t === 'light' || t === 'system' ? t : 'dark'
  }

  /** Changes the window's look now, and keeps it for this computer. */
  async setAppearance(a: Appearance): Promise<void> {
    const was = this.appearance
    this.appearance = a
    document.documentElement.dataset.theme = a
    try {
      await api.saveSettings({ appearance: a })
    } catch (e) {
      this.appearance = was
      document.documentElement.dataset.theme = was
      this.toast('error', `Couldn’t keep that setting: ${(e as Error).message}`)
    }
  }

  /** Changes one of the song's tasks. The list is changed here first (it
   * answers at once), the engine's answer replaces it, and changes go to
   * the engine one at a time, in the order they were made. */
  task(op: TaskOp, arg: string, text = '', stage = '', local?: (tasks: Task[]) => Task[]): Promise<Task | null | undefined> {
    const p = this.project
    if (local) this.tasks = local(this.tasks.map(t => ({ ...t })))
    const run = this.taskQueue.then(async () => {
      try {
        const r = await api.task(p, op, arg, text, stage)
        if (p === this.project) this.tasks = r.tasks
        void this.loadProjects() // (the list says how many are left)
        return r.task
      } catch (e) {
        const err = e as ApiError
        this.toast('error', err.message, err.hint)
        if (p === this.project) this.tasks = await api.tasks(p).catch(() => this.tasks)
        return undefined
      }
    })
    this.taskQueue = run
    return run
  }

  /** Opens History at a version. */
  openVersion(id: string): void {
    this.showVersion = id
    this.jump('history')
  }

  /** A link to another tab: it's shown, and focus moves into it (so
   * keyboard and screen reader users land there too). */
  jump(tab: AppState['tab']): void {
    this.jumped = true
    this.tab = tab
  }

  /** Asks before going ahead: true for the yes button, false for Cancel or Esc. */
  async confirm(q: Omit<Confirm, 'answer'>): Promise<boolean> {
    this.confirming?.answer(false) // (only one question at a time)
    const yes = await new Promise<boolean>(answer => (this.confirming = { ...q, answer }))
    this.confirming = null
    return yes
  }

  /** A message in the corner. An error stays until it's dismissed (it says
   * what to do next, and a musician mid-take may not read it at once);
   * others go after a few seconds, but not while they're pointed at or
   * focused. */
  toast(kind: Toast['kind'], text: string, hint = '', action?: Toast['action']): void {
    const id = this.nextToast++
    this.toasts = [...this.toasts, { id, kind, text, hint, action }]
    if (kind !== 'error') this.expire(id, action ? AppState.ACTION_TOAST_MS : AppState.TOAST_MS)
  }

  static TOAST_MS = 4500
  static ACTION_TOAST_MS = 12000 // (time to read it and change your mind)

  /** Says a discard happened, with Undo: puts back what it threw away. */
  discarded(text: string): void {
    this.toast('ok', text, '', {
      label: 'Undo',
      run: () => void this.act('Putting it back', () => api.undoDiscard(this.project), () => 'Put back',
        { action: 'discard', body: { undo: true } }).catch(() => {}),
    })
  }

  /** Says parked changes were thrown away, with Undo: they're parked again. */
  discardedParked(place: string): void {
    this.toast('ok', 'Parked changes discarded', '', {
      label: 'Undo',
      run: () => void this.act('Bringing them back', () => api.restoreParked(this.project, place),
        () => 'The parked changes are back').catch(() => {}),
    })
  }

  private expire(id: number, ms: number): void {
    setTimeout(() => (this.toastsHeld ? this.expire(id, 1500) : this.dismiss(id)), ms)
  }

  dismiss(id: number): void {
    this.toasts = this.toasts.filter(t => t.id !== id)
  }

  /** What a switch or goto did with changes not committed, said plainly. */
  static moveNote(m: Move): string {
    const parts = [`Now on ${m.branch}${m.older ? ', an older version' : ''}`]
    const n = (p: Parked) => (p.files === 1 ? 'change' : `changes (${p.files} files)`)
    if (m.parked) parts.push(`Your unsaved ${n(m.parked)} ${m.parked.files === 1 ? 'waits' : 'wait'} on ${m.parked.branch}`)
    if (m.restored) parts.push(`Your changes here are back${m.restored.merged ? ', with what came since' : ''}`)
    if (m.waiting) parts.push('Changes waiting here need a look: see Parked changes')
    return parts.join('. ') + '.'
  }

  /** Live has a set of this project open: the name, "?" or "". */
  get liveBlocks(): string {
    return this.live.open_set || ''
  }
}

export const app = new AppState()
