// The shapes `dcm ... --json` gives (R3V's fields), as the API returns them.

export interface Version {
  id: string
  time: string // RFC 3339
  author: string
  message: string // title, blank line, details
  parents: string[]
  made_on?: string
  branches?: string[]
  merged_count?: number
  wip?: boolean
  // Kept beside the history (.r3v/labels.json): only those it has.
  tags?: string[] // milestones: "Demo", "Mix", "Master", ...
  note?: string
  star?: boolean
  hidden?: boolean // hidden from history (nothing is deleted)
  tasks_done?: string[] // the song's tasks ticked while on this version
  summary?: string // what it changed, in one line (once worked out)
}

/** One of the song's tasks: the same on every branch and version (.r3v/tasks.json). */
export interface Task {
  id: string
  text: string
  done: boolean
  added?: string
  added_in?: string // the version it was added on
  done_at?: string
  done_in?: string // the version it was ticked on
  stage?: string // Recording, Editing, Mixing, Mastering, Admin (or the song's own)
}

export type TaskOp = 'add' | 'done' | 'undo' | 'remove' | 'edit' | 'move' | 'stage'

/** The stages a task can have, in the order of the work; colours as in the Music Projects template. */

export type Appearance = 'dark' | 'light' | 'system'

/** The window's settings for this computer (GET/PUT /api/settings). */
/** A milestone or a stage in the lists every song shares: its colour, a
 * code like "#ff8a3d"; a milestone's status, the Notion Status the song's
 * card moves to ("" none; not there: the Notion template's own). */
export interface ListItem {
  name: string
  color: string
  status?: string
}

export type ListKind = 'milestones' | 'stages'

export interface ListResult {
  milestones?: ListItem[]
  stages?: ListItem[]
  songs?: { name: string; path: string; count: number }[] // a rename: the songs it changed
  skipped?: { name: string; path: string; why: string }[] // ...and those it couldn't
  removed?: ListItem
}

export interface Settings {
  appearance: Appearance
  milestones: ListItem[]
  stages: ListItem[]
  check_updates: boolean
  tab_order?: TabName[]
}

/** GET /api/tracks: one track of a set in a version. */
export interface VersionTrack {
  id: string
  name: string
  kind: string // MidiTrack, AudioTrack, GroupTrack, ReturnTrack
  group: string // the group track it's in ("" when none)
  here: boolean // today's set has a track with this id
}

/** GET /api/blame: the version that last changed a track, on the way to a version. */
export interface TrackChange {
  id: string
  name: string
  changed: { version: string; time: string; author: string; title: string }
}

export type TabName = 'changes' | 'tasks' | 'branches' | 'history'

/** GET /api/update: the latest release, when the check is on. */
export interface UpdateInfo {
  enabled: boolean
  current: string
  latest?: string
  url?: string
  newer?: boolean
}

/** Notion (optional): the connection (never a key) and the song's link. */
export interface NotionInfo {
  connection: { connected: boolean; kind?: 'mcp' | 'token'; workspace?: string; renew_by?: number }
  link?: {
    song: string
    title: string
    workspace: string
    profile: string
    comments: boolean
    milestones: boolean
    synced_at?: string
    last_error?: { code: string; message: string; at: string }
    /** Stages a task here has that Notion's Task Type didn't take (left empty there), and why. */
    stages_left_out?: Record<string, string>
  }
  waiting?: number // changes not sent yet
}

export interface NotionSong {
  id: string
  title: string
  status: string
  match: boolean // the same name as this project
}

export interface NotionProfile {
  name: string
  songs: { database: string; title: string; status?: string; new?: Record<string, string>; capitals?: boolean }
  tasks: { database: string; title: string; status: string; song: string; new_status?: string; done?: string }
  milestones: Record<string, string>
}

export interface NotionSync {
  sent: number
  pulled: number
  added: number
  left: number
  error?: { code: string; message: string }
  /** Stages Notion's Task Type didn't take (left empty there), and why. */
  stages_left_out?: Record<string, string>
}

/** "When this happens, run this": kept in your own settings (actions.json), never in the project. */
export interface Action {
  id: string
  project: string // a project folder, or "*" for every project
  on: string[] // version.saved, milestone.tagged, task.added, task.done
  name?: string
  run?: string // a script's full path
  webhook?: string // a web address
}

export interface ActionsInfo {
  actions: Action[]
  events: string[]
  log: string[] // what happened lately
}

/** A version's labels, as the tag and note routes answer. */
export interface Labels {
  version: string
  tags?: string[]
  note?: string
  star?: boolean
  hidden?: boolean
}

export interface Tags {
  tags: { name: string; versions: string[] }[] // newest first
  suggested: string[]
}

export type Weight = 'noise' | 'tidy' | 'mix' | 'sound' | 'arrangement'

export interface Change {
  path: string
  status: 'added' | 'modified' | 'deleted' | 'renamed' | 'untracked'
  from?: string
  edited?: boolean
  set_changes?: string[] // a Live Set's tracks, devices, clips changed, one line each
  weight?: Weight
  live?: string // a set: the Live that last saved it ("Ableton Live 12.4.17")
}

export interface Parked {
  branch: string
  at?: string
  base: string
  files: number
  bytes: number
  since: string
  merged?: boolean
}

/** How far reading a song's files has got (GET /api/progress). */
export interface Progress {
  done: number // bytes read so far
  total: number // bytes to read
  files_done: number
  files: number
  seconds: number // since it began
}

/** The song Live has open (GET /api/current). */
/** A song not in the list yet, where Live's log says it is. */
export interface FoundSong {
  set: string
  project: string
  name?: string // the name its versions were given, else its folder's
  versions?: boolean // it has versions already (a .r3v folder)
}

export interface LiveSong {
  project: string // a listed project whose set is open ("" when none)
  found?: FoundSong | null // a song not listed yet, from Live's log
  untitled?: boolean // Live's open song was never saved
}

/** What changed in one file, in plain words (the engine's project/details.py). */
export interface FileDetails {
  summary: string // one line: what a glance should tell
  lines?: string[] // the details, for any file but a set
  set?: string[] // a Live Set's changes, said exactly, one line each (as set_changes)
  view_only?: boolean // a set whose only change is Live's view
}

export interface Status {
  project: string
  branch: string
  version: string
  on_older_version: boolean
  latest?: string
  changes: Change[]
  details?: Record<string, FileDetails> // by path
  parked?: Parked[]
  in_use?: string[]
  busy?: boolean
  recovered?: { action: string; version: string; relinked: string[] }
}

export interface Branch {
  key: string
  name: string
  head: string
  current: boolean
  latest?: Version
}

export interface Conflict {
  key: string
  file: string
  unit: string
  description: string
  can_keep_both: boolean
  hunk?: number
  // One setting inside a track (key …#track:<id>/<setting>), with its value
  // on each side, for people ("-12.0 dB", "On", "edited automation").
  setting?: string
  ours_value?: string
  theirs_value?: string
}

export interface Move {
  branch: string
  to: string
  older: boolean
  relinked: string[]
  parked?: Parked
  restored?: Parked
  waiting?: Parked
}

export interface CommitResult {
  action: string // local | nothing-changed
  saved: Version | null
  from: string
  to: string
}

export interface MergeResult {
  action: string // merged | up-to-date
  saved: Version | null
  merged: string[]
  relinked: string[]
  kept_work?: boolean
}

export interface UndoPreview {
  action: string // undo | nothing
  version: Version
  changes: Change[]
  conflicts: Conflict[]
  message: string
}

export interface UndoResult {
  action: string // undone
  undone: string
  saved: Version
  merged: string[]
  relinked: string[]
  kept_work?: boolean
}

export interface MergePreview {
  action: string
  versions: Version[]
  changes: Change[]
  conflicts: Conflict[]
  message: string
}

export interface DiffFile {
  path: string
  status: string
  from?: string
  kind: string // set | audio | midi | live | other
  set_changes?: string[]
  added?: number
  removed?: number
  hunks?: { lines: { kind: 'same' | 'add' | 'del'; old: number; new: number; text: string }[] }[]
  details?: FileDetails
}

export interface Project {
  path: string
  name: string
  missing: boolean
  // Where it's at (when it could be read):
  branch?: string
  last?: { time: string; message: string } // its latest version
  tag?: string // its newest milestone tag
  todos?: number // the song's open tasks
  changes?: number // files changed since that version
}

export interface Live {
  running: boolean
  open_set?: string // "" none, "?" can't tell, else the set's file name
}

export type Choice = 'ours' | 'theirs' | 'both'

/** The engine moving Live off the set, rewriting the files and opening the
 * set again (an action from the plug-in while Live has the set open). */
/** Before a hand-off: what Live will do that the musician should know. */
export interface HandOffAhead {
  set: string
  saved_with: string // "Ableton Live 12.3.1"
  live: string // the running Live, "12.4.17"
  older: boolean // saved by an older Live: it offers Save As… instead of saving over it
  window_gone: boolean // the version it goes to has no DAW Commit on a track
}

export interface HandOff {
  action: string
  state: 'closing' | 'working' | 'reopening' | 'done' | 'failed' | 'cancelled'
  set: string
  message: string
  ok: boolean
  result: { ok: boolean; result?: any; error?: { message: string } } | null
}

/** dcm backup: just the set(s) in the project's vc-backups folder, or a
 * project of its own next to this one with every sample copied in. */
export interface BackupResult {
  kind: 'save' | 'collect'
  version: string
  files: string[] // absolute paths of the sets written
  folder?: string // collect: the copy's folder
}

/** What a backup with every sample copies. */
export interface BackupSize {
  version: string
  files: number
  samples: number
  bytes: number
}

/** A backup with every sample, copying in the background. */
export interface BackupJob {
  ref: string
  state: 'copying' | 'done' | 'failed' | 'stopped'
  folder: string
  done: number
  total: number
  samples: number
  message: string
  result: BackupResult | null
}

/** What one version changed, file by file (dcm show). */
export interface Shown {
  version: Version
  changes: Change[]
}

/** A version that changed a file (dcm log --file), newest first. */
export interface FileVersion {
  version: Version
  status: 'added' | 'modified' | 'deleted' | 'renamed'
  path: string // where the file was in that version
  from?: string // renamed: where it was before
}

/** The project check (dcm check): R3V's Inventory. */
export interface ProjectCheck {
  files: number
  bytes: number
  ignored: number // left out by the rules (Live's .asd files, caches)
  ignored_bytes: number
  sets: { path: string; version: string; creator: string; error: string; plugins: { name: string; format: string }[] }[]
  samples: {
    in_project: number
    pack_refs: number
    packs: string[]
    missing: string[]
    external: { path: string; size: number }[]
  }
}

/** The search as the engine keeps it between windows (each step has Live
 * reopen the set, and the plug-in's window starts again with it). */
export interface BisectSaved {
  list: Version[]
  bad: number
  good: number
  skipped: string[]
  at: string | null // the id being checked
  broke: string | null // the answer, once found
}
