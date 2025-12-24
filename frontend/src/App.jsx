import React, { useEffect, useMemo, useRef, useState } from 'react'

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'
const LS_KEY = 'bunny_ryzen_apu_control_state_v1'

async function fetchJson(path, options) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options
  })
  const text = await res.text()
  let data
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = text
  }
  if (!res.ok) {
    const message = typeof data === 'string' ? data : JSON.stringify(data)
    throw new Error(message || `Request failed: ${res.status}`)
  }
  return data
}

function buildDefaultConfig(options) {
  const defaults = {}
  for (const opt of options) {
    if (opt.type === 'bool') {
      defaults[opt.key] = opt.key === 'show_info'
    } else {
      defaults[opt.key] = ''
    }
  }
  return defaults
}

function normalizeConfig(config, options) {
  const out = {}
  for (const opt of options) {
    if (opt.supported === false) {
      out[opt.key] = opt.type === 'bool' ? false : null
      continue
    }
    const value = config[opt.key]
    if (opt.type === 'bool') {
      out[opt.key] = Boolean(value)
    } else {
      out[opt.key] = value === '' || value === null || value === undefined ? null : Number(value)
    }
  }
  return out
}

function applyStateConfig(defaults, stateConfig) {
  const next = { ...defaults }
  if (!stateConfig) return next
  for (const key of Object.keys(defaults)) {
    const value = stateConfig[key]
    if (typeof defaults[key] === 'boolean') {
      next[key] = Boolean(value)
    } else if (value === null || value === undefined) {
      next[key] = ''
    } else {
      next[key] = value
    }
  }
  return next
}

function isEmptyConfig(config, defaults) {
  if (!config) return true
  for (const key of Object.keys(defaults)) {
    const defValue = defaults[key]
    const value = config[key]
    if (typeof defValue === 'boolean') {
      if (Boolean(value) !== defValue) return false
    } else if (value !== null && value !== undefined && value !== '') {
      return false
    }
  }
  return true
}

export default function App() {
  const [options, setOptions] = useState([])
  const [config, setConfig] = useState({})
  const [profiles, setProfiles] = useState([])
  const [profileName, setProfileName] = useState('')
  const [selectedProfileId, setSelectedProfileId] = useState(null)
  const [status, setStatus] = useState({ type: 'idle', message: '' })
  const [commandPreview, setCommandPreview] = useState('')
  const [hydrated, setHydrated] = useState(false)
  const [appState, setAppState] = useState(null)
  const [telemetry, setTelemetry] = useState(null)
  const [applyWarnings, setApplyWarnings] = useState([])
  const saveTimer = useRef(null)

  useEffect(() => {
    async function load() {
      try {
        const optData = await fetchJson('/api/options')
        const optList = optData.options || []
        setOptions(optList)

        let stateData = null
        try {
          stateData = await fetchJson('/api/state')
        } catch (err) {
          console.warn('State load failed', err)
        }
        setAppState(stateData)

        const stored = localStorage.getItem(LS_KEY)
        const localState = stored ? JSON.parse(stored) : null
        const defaults = buildDefaultConfig(optList)
        const localEmpty = isEmptyConfig(localState?.config, defaults)
        const stateEmpty = isEmptyConfig(stateData?.config, defaults)
        const preferredConfig = !localEmpty ? localState?.config : !stateEmpty ? stateData?.config : null
        const mergedConfig = applyStateConfig(defaults, preferredConfig)
        setConfig(mergedConfig)
        if (localState?.last_profile_id) {
          setSelectedProfileId(localState.last_profile_id)
        } else if (stateData?.last_profile_id) {
          setSelectedProfileId(stateData.last_profile_id)
        }

        const profData = await fetchJson('/api/profiles')
        setProfiles(profData)

        if (localState?.last_profile_id) {
          const match = profData.find((p) => p.id === localState.last_profile_id)
          if (match) setProfileName(match.name)
        } else if (stateData?.last_profile_id) {
          const match = profData.find((p) => p.id === stateData.last_profile_id)
          if (match) setProfileName(match.name)
        }
        setHydrated(true)

        try {
          const telem = await fetchJson('/api/telemetry')
          setTelemetry(telem)
        } catch (err) {
          console.warn('Telemetry load failed', err)
        }
      } catch (err) {
        setStatus({ type: 'error', message: err.message })
      }
    }
    load()
  }, [])

  useEffect(() => {
    if (!hydrated || options.length === 0) return
    const payload = {
      config: normalizeConfig(config, options),
      last_profile_id: selectedProfileId
    }
    localStorage.setItem(LS_KEY, JSON.stringify(payload))
    if (saveTimer.current) clearTimeout(saveTimer.current)
    saveTimer.current = setTimeout(() => {
      fetchJson('/api/state', {
        method: 'PUT',
        body: JSON.stringify(payload)
      }).catch((err) => console.warn('State save failed', err))
    }, 600)
    return () => {
      if (saveTimer.current) clearTimeout(saveTimer.current)
    }
  }, [config, selectedProfileId, options, hydrated])

  const labelMap = useMemo(() => {
    const map = {}
    for (const opt of options) {
      map[opt.key] = opt
    }
    return map
  }, [options])

  function formatDefaultNote(opt) {
    const unit = opt.unit ? ` ${opt.unit}` : ''
    const hasDefault = opt.default_5600u !== null && opt.default_5600u !== undefined
    const value = hasDefault ? opt.default_5600u : opt.estimate_5600u
    let valueText = '—'
    if (opt.type === 'bool') {
      valueText = value ? 'Enabled' : 'Disabled'
    } else if (value !== null && value !== undefined) {
      valueText = `${value}${unit}`
    }
    if (hasDefault) {
      return { text: `Default (5600U): ${valueText}`, unknown: false }
    }
    if (value !== null && value !== undefined) {
      return {
        text: `Default (5600U): unknown (safe estimate ${valueText})`,
        unknown: true
      }
    }
    return { text: 'Default (5600U): unknown', unknown: true }
  }

  function formatEntry(key, value) {
    const meta = labelMap[key]
    const label = meta?.label || key
    const unit = meta?.unit
    if (typeof value === 'boolean') {
      return { label, value: value ? 'Enabled' : 'Disabled', unit: unit || '' }
    }
    if (value === null || value === undefined || value === '') return null
    return { label, value: value, unit: unit || '' }
  }

  function buildEntryList(sourceConfig) {
    if (!sourceConfig) return []
    return Object.entries(sourceConfig)
      .map(([key, value]) => formatEntry(key, value))
      .filter(Boolean)
  }

  const lastAppliedEntries = useMemo(
    () => buildEntryList(appState?.last_applied),
    [appState, labelMap]
  )

  const liveEntries = useMemo(
    () => buildEntryList(telemetry?.ryzenadj),
    [telemetry, labelMap]
  )

  async function refreshTelemetry() {
    try {
      const telem = await fetchJson('/api/telemetry')
      setTelemetry(telem)
    } catch (err) {
      setStatus({ type: 'error', message: `Telemetry failed: ${err.message}` })
    }
  }

  async function refreshState() {
    try {
      const stateData = await fetchJson('/api/state')
      setAppState(stateData)
    } catch (err) {
      console.warn('State refresh failed', err)
    }
  }

  const grouped = useMemo(() => {
    const map = new Map()
    for (const opt of options) {
      const group = opt.group || 'Other'
      if (!map.has(group)) map.set(group, [])
      map.get(group).push(opt)
    }
    return Array.from(map.entries())
  }, [options])

  function updateField(key, value) {
    setConfig((prev) => ({ ...prev, [key]: value }))
  }

  function mergeUnsupported(nextKeys) {
    if (!nextKeys || nextKeys.length === 0) return
    setOptions((prev) =>
      prev.map((opt) =>
        nextKeys.includes(opt.key) ? { ...opt, supported: false } : opt
      )
    )
  }

  async function refreshProfiles() {
    const data = await fetchJson('/api/profiles')
    setProfiles(data)
  }

  async function handleApply(dryRun) {
    setStatus({ type: 'working', message: dryRun ? 'Building command...' : 'Applying settings...' })
    try {
      const payload = {
        config: normalizeConfig(config, options),
        dry_run: dryRun
      }
      const data = await fetchJson('/api/apply', {
        method: 'POST',
        body: JSON.stringify(payload)
      })
      if (dryRun) {
        setCommandPreview(data.command || '')
        setApplyWarnings([])
        setStatus({ type: 'ok', message: 'Command preview updated.' })
      } else {
        const warnings = data?.warnings || []
        setApplyWarnings(warnings)
        if (data?.unsupported?.length) {
          mergeUnsupported(data.unsupported)
        } else if (data?.rejected?.length) {
          mergeUnsupported(data.rejected)
        }
        if (warnings.length > 0) {
          setStatus({ type: 'warn', message: 'Applied with warnings.' })
        } else {
          setStatus({ type: 'ok', message: 'Settings applied.' })
        }
        refreshTelemetry()
        refreshState()
      }
    } catch (err) {
      setApplyWarnings([])
      setStatus({ type: 'error', message: err.message })
    }
  }

  async function handleSaveProfile() {
    if (!profileName.trim()) {
      setStatus({ type: 'error', message: 'Profile name is required.' })
      return
    }
    setStatus({ type: 'working', message: 'Saving profile...' })
    try {
      const payload = {
        name: profileName.trim(),
        config: normalizeConfig(config, options)
      }
      let saved
      if (selectedProfileId) {
        saved = await fetchJson(`/api/profiles/${selectedProfileId}`, {
          method: 'PUT',
          body: JSON.stringify({ name: payload.name, config: payload.config })
        })
      } else {
        saved = await fetchJson('/api/profiles', {
          method: 'POST',
          body: JSON.stringify(payload)
        })
      }
      await refreshProfiles()
      if (saved?.id) {
        setSelectedProfileId(saved.id)
        setProfileName(saved.name)
      }
      setStatus({ type: 'ok', message: 'Profile saved.' })
    } catch (err) {
      setStatus({ type: 'error', message: err.message })
    }
  }

  function handleNewProfile() {
    setSelectedProfileId(null)
    setProfileName('')
    setConfig(buildDefaultConfig(options))
    setCommandPreview('')
  }

  function handleLoadProfile(profile) {
    setSelectedProfileId(profile.id)
    setProfileName(profile.name)
    const nextConfig = buildDefaultConfig(options)
    for (const key of Object.keys(nextConfig)) {
      const value = profile.config[key]
      if (typeof nextConfig[key] === 'boolean') {
        nextConfig[key] = Boolean(value)
      } else if (value === null || value === undefined) {
        nextConfig[key] = ''
      } else {
        nextConfig[key] = value
      }
    }
    setConfig(nextConfig)
  }

  async function handleDeleteProfile(profileId) {
    setStatus({ type: 'working', message: 'Deleting profile...' })
    try {
      await fetchJson(`/api/profiles/${profileId}`, { method: 'DELETE' })
      await refreshProfiles()
      if (selectedProfileId === profileId) {
        handleNewProfile()
      }
      setStatus({ type: 'ok', message: 'Profile deleted.' })
    } catch (err) {
      setStatus({ type: 'error', message: err.message })
    }
  }

  async function handleApplyProfile(profileId) {
    setStatus({ type: 'working', message: 'Applying profile...' })
    try {
      const data = await fetchJson(`/api/profiles/${profileId}/apply`, { method: 'POST' })
      const warnings = data?.warnings || []
      setApplyWarnings(warnings)
      if (data?.unsupported?.length) {
        mergeUnsupported(data.unsupported)
      } else if (data?.rejected?.length) {
        mergeUnsupported(data.rejected)
      }
      if (warnings.length > 0) {
        setStatus({ type: 'warn', message: 'Profile applied with warnings.' })
      } else {
        setStatus({ type: 'ok', message: 'Profile applied.' })
      }
      refreshTelemetry()
      refreshState()
    } catch (err) {
      setApplyWarnings([])
      setStatus({ type: 'error', message: err.message })
    }
  }

  return (
    <div className="app">
      <header className="hero">
        <div className="hero-copy">
          <p className="eyebrow">Ryzen 5 5500U · APU Control</p>
          <h1>Bunny Ryzen APU Control</h1>
          <p className="subtitle">
            Full control over every RyzenAdj knob — power, thermals, clocks, OC, and hidden toggles —
            with profile-based workflows.
          </p>
          <div className="hero-badges">
            <span>Profiles</span>
            <span>Safe Preview</span>
            <span>RyzenAdj</span>
          </div>
        </div>
        <div className="hero-art">
          <img src="/bunny-hero.svg" alt="Bunny mascot" />
          <div className="hero-caption">
            <strong>Hop into performance.</strong>
            <span>Preview before you apply.</span>
          </div>
        </div>
        <div className="status">
          <span className={`status-pill ${status.type}`}>{status.message || 'Ready.'}</span>
          <div className="status-actions">
            <button className="btn ghost" onClick={() => handleApply(true)}>
              Preview Command
            </button>
            <button className="btn primary" onClick={() => handleApply(false)}>
              Apply Now
            </button>
          </div>
          {commandPreview && (
            <div className="preview">
              <span>Command</span>
              <code>{commandPreview}</code>
            </div>
          )}
          {applyWarnings.length > 0 && (
            <div className="warning-box">
              <strong>Warnings</strong>
              <ul>
                {applyWarnings.map((warn) => (
                  <li key={warn}>{warn}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </header>

      <main className="layout">
        <section className="panel profiles">
          <div className="panel-header">
            <h2>Profiles</h2>
            <button className="btn ghost" onClick={handleNewProfile}>New</button>
          </div>
          <div className="profile-editor">
            <label>
              Profile Name
              <input
                value={profileName}
                onChange={(e) => setProfileName(e.target.value)}
                placeholder="e.g. Max FPS"
              />
            </label>
            <div className="profile-actions">
              <button className="btn primary" onClick={handleSaveProfile}>Save</button>
              {selectedProfileId && (
                <button className="btn danger" onClick={() => handleDeleteProfile(selectedProfileId)}>
                  Delete
                </button>
              )}
            </div>
          </div>

          <div className="profile-list">
            {profiles.length === 0 && <p className="muted">No profiles yet.</p>}
            {profiles.map((profile) => (
              <div key={profile.id} className={`profile-card ${selectedProfileId === profile.id ? 'active' : ''}`}>
                <div>
                  <h3>{profile.name}</h3>
                  <p className="meta">Updated {new Date(profile.updated_at).toLocaleString()}</p>
                </div>
                <div className="card-actions">
                  <button className="btn ghost" onClick={() => handleLoadProfile(profile)}>Load</button>
                  <button className="btn ghost" onClick={() => handleApplyProfile(profile.id)}>Apply</button>
                </div>
              </div>
            ))}
          </div>

          <div className="bunny-notes">
            <div className="bunny-card">
              <img src="/bunny-sparkle.svg" alt="Sparkle bunny" />
              <div>
                <strong>Max FPS</strong>
                <p>Crank power + clocks, then save as a profile.</p>
              </div>
            </div>
            <div className="bunny-card">
              <img src="/bunny-sleep.svg" alt="Sleepy bunny" />
              <div>
                <strong>Quiet Mode</strong>
                <p>Lower temps for cooler, calmer sessions.</p>
              </div>
            </div>
          </div>
        </section>

        <section className="panel config">
          <div className="panel-header">
            <h2>Configuration</h2>
            <span className="muted">Leave a value empty to skip it.</span>
          </div>
          <div className="groups">
            {grouped.map(([group, opts], idx) => (
              <div key={group} className="group" style={{ animationDelay: `${idx * 40}ms` }}>
                <h3>{group}</h3>
                <div className="grid">
                  {opts.map((opt) => (
                    (() => {
                      const defaultNote = formatDefaultNote(opt)
                      const labelUnknown = defaultNote.unknown
                      return (
                    <label
                      key={opt.key}
                      className={`field ${opt.type === 'bool' ? 'toggle' : ''} ${opt.supported === false ? 'unsupported' : ''}`}
                    >
                      <span>
                        <strong className={`label-text ${labelUnknown ? 'unknown-default' : ''}`}>
                          {opt.label}
                        </strong>
                        {opt.unit ? <em>{opt.unit}</em> : null}
                        <span className="info-wrap">
                          <button className="info-button" type="button" aria-label={`${opt.label} info`}>i</button>
                          <span className="info-tooltip">
                            <span className="tooltip-title">{opt.label}</span>
                            <span className="tooltip-body">{opt.description || 'No description available.'}</span>
                            <span className={`tooltip-default ${labelUnknown ? 'unknown' : ''}`}>
                              {defaultNote.text}
                            </span>
                          </span>
                        </span>
                        {opt.supported === false ? <em className="unsupported-badge">Unsupported</em> : null}
                      </span>
                      {opt.type === 'bool' ? (
                        <input
                          type="checkbox"
                          checked={Boolean(config[opt.key])}
                          onChange={(e) => updateField(opt.key, e.target.checked)}
                          disabled={opt.supported === false}
                        />
                      ) : (
                        <input
                          type="number"
                          inputMode="numeric"
                          value={config[opt.key] ?? ''}
                          onChange={(e) => updateField(opt.key, e.target.value)}
                          placeholder={opt.supported === false ? 'Unsupported' : '—'}
                          disabled={opt.supported === false}
                        />
                      )}
                    </label>
                      )
                    })()
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>
      </main>

      <section className="panel telemetry">
        <div className="panel-header">
          <h2>Readback</h2>
          <button className="btn ghost" onClick={refreshTelemetry}>Refresh</button>
        </div>
        <div className="telemetry-grid">
          <div className="telemetry-card">
            <div className="telemetry-header">
              <h3>Last Applied</h3>
              <span className="muted">{appState?.last_applied ? 'Saved' : 'None yet'}</span>
            </div>
            <div className="kv-grid">
              {lastAppliedEntries.map((entry) => (
                <div key={entry.label} className="kv-item">
                  <span>{entry.label}</span>
                  <strong>{entry.value}{entry.unit ? ` ${entry.unit}` : ''}</strong>
                </div>
              ))}
              {lastAppliedEntries.length === 0 && (
                <p className="muted">No applied values yet.</p>
              )}
            </div>
          </div>
          <div className="telemetry-card">
            <div className="telemetry-header">
              <h3>Live Telemetry</h3>
              <span className="muted">{telemetry?.timestamp ? new Date(telemetry.timestamp).toLocaleString() : 'Unavailable'}</span>
            </div>
            <div className="kv-grid">
              <div className="kv-item">
                <span>CPU Governor</span>
                <strong>{telemetry?.cpu?.governor || '—'}</strong>
              </div>
              <div className="kv-item">
                <span>CPU Freq</span>
                <strong>{telemetry?.cpu?.cur_mhz ? `${telemetry.cpu.cur_mhz} MHz` : '—'}</strong>
              </div>
              <div className="kv-item">
                <span>CPU Min/Max</span>
                <strong>
                  {telemetry?.cpu?.min_mhz
                    ? `${telemetry.cpu.min_mhz} / ${telemetry.cpu.max_mhz} MHz`
                    : '—'}
                </strong>
              </div>
            </div>
            <div className="kv-grid">
              {liveEntries.map((entry) => (
                <div key={`live-${entry.label}`} className="kv-item">
                  <span>{entry.label}</span>
                  <strong>{entry.value}{entry.unit ? ` ${entry.unit}` : ''}</strong>
                </div>
              ))}
            </div>
            <div className="gpu-block">
              <h4>iGPU (amdgpu_pm_info)</h4>
              {!telemetry?.gpu?.available && <p className="muted">Not available.</p>}
              {telemetry?.gpu?.available && (
                <div className="kv-grid">
                  {Object.entries(telemetry.gpu.stats || {}).map(([key, value]) => (
                    <div key={key} className="kv-item">
                      <span>{key.toUpperCase()}</span>
                      <strong>{value}</strong>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
