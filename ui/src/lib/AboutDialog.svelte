<script lang="ts">
  // About and help: which DAW Commit this is, an optional check for a newer
  // one (off unless turned on), the user guide and the privacy note, and a
  // problem report to paste into a bug report. The report is shown to copy:
  // nothing is sent anywhere from here.
  import Modal from './Modal.svelte'
  import { api } from './api'
  import { app } from './state.svelte'

  let { onclose }: { onclose: () => void } = $props()

  let version = $state('')
  let build = $state('') // (a test build: "test e22eecc")
  let report = $state('')
  let making = $state(false)
  let copied = $state(false)
  let failed = $state('')
  let box: HTMLTextAreaElement | undefined = $state()

  $effect(() => {
    void api.version().then(v => { version = v.version; build = v.build ?? '' }, () => {})
  })

  async function makeReport() {
    making = true
    failed = ''
    try {
      report = (await api.report()).text
    } catch (e) {
      failed = (e as Error).message
    } finally {
      making = false
    }
  }

  async function copy() {
    copied = false
    try {
      await navigator.clipboard.writeText(report)
      copied = true
    } catch {
      box?.focus() // (no clipboard here: select it for ⌘C / Ctrl+C instead)
      box?.select()
    }
  }

  const open = (name: 'guide' | 'issue' | 'privacy' | 'release') => void api.openLink(name).catch(() => {})
</script>

<Modal label="About DAW Commit" {onclose} width={600}>
  <h2>DAW Commit {version}</h2>
  {#if build}<p class="small warn">This is a test build ({build}), made to try out changes. It isn’t a release.</p>{/if}
  <p class="muted small">Version control for Ableton Live: save versions of your song, try ideas on branches, and
    merge them back.</p>

  <div class="links">
    <button class="ghost" onclick={() => open('guide')}>User guide</button>
    <button class="ghost" onclick={() => open('privacy')}>What it sends where (privacy)</button>
  </div>

  <label class="check">
    <input type="checkbox" checked={app.checkUpdates} onchange={e => void app.setCheckUpdates(e.currentTarget.checked)} />
    <span>Tell me when a new version is out
      <span class="faint small">Asks GitHub once a day. Nothing about you or your songs is sent.</span></span>
  </label>
  {#if app.update?.newer}
    <p class="small">DAW Commit {app.update.latest} is out.
      <button class="ghost tiny" onclick={() => open('release')}>See what’s new</button></p>
  {/if}

  <h3>Something not working?</h3>
  <p class="muted small">Make a problem report and paste it into a bug report. It says which DAW Commit, which
    computer and which Live, and the end of the engine’s log, with your user name, keys and email addresses taken
    out. Read it before you share it.</p>
  {#if !report}
    <button disabled={making} onclick={makeReport}>{making ? 'Making it…' : 'Make a problem report'}</button>
  {:else}
    <textarea bind:this={box} readonly rows="8" aria-label="Problem report" value={report}></textarea>
    <div class="links">
      <button class="primary" onclick={copy}>Copy</button>
      <button class="ghost" onclick={() => open('issue')}>Report a problem on GitHub</button>
      {#if copied}<span class="ok small" role="status">Copied</span>{/if}
    </div>
  {/if}
  {#if failed}<p class="error small" role="alert">{failed}</p>{/if}

  <div class="foot"><button onclick={onclose}>Close</button></div>
</Modal>

<style>
  h2 {
    margin: 0 0 6px;
  }

  h3 {
    margin: 18px 0 4px;
    font-size: var(--fs-lg);
  }

  .links {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin: 10px 0;
  }

  .check {
    display: flex;
    gap: 8px;
    align-items: flex-start;
    margin: 12px 0 4px;
  }

  .check span {
    display: grid;
    gap: 2px;
  }

  textarea {
    width: 100%;
    font-family: var(--mono);
    font-size: var(--fs-xs);
    margin-top: 6px;
  }

  .foot {
    display: flex;
    justify-content: flex-end;
    margin-top: 14px;
  }
</style>
