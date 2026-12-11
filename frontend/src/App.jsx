import { useCallback, useEffect, useState } from 'react'
import './App.css'

const API = 'http://127.0.0.1:5000'

const navItems = [
  ['dashboard', 'Dashboard'],
  ['profile', 'My Profile'],
  ['plan', 'Study Plan'],
  ['interview', 'AI Mock Interview'],
  ['memory', 'Learning Memory'],
  ['analytics', 'Performance Analytics'],
  ['feedback', 'Feedback'],
  ['chat', 'AI Assistant'],
]

function App() {
  const [page, setPage] = useState('dashboard')
  const [studentId, setStudentId] = useState(() => Number(localStorage.getItem('prepmate_student_id')) || null)
  const [profile, setProfile] = useState(null)
  const [memory, setMemory] = useState(null)
  const [analytics, setAnalytics] = useState(null)
  const [adaptation, setAdaptation] = useState(null)
  const [plan, setPlan] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function api(path, options = {}) {
    const response = await fetch(`${API}${path}`, {
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
      ...options,
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || 'Request failed')
    return data
  }

  const refresh = useCallback(async (id = studentId) => {
    if (!id) return
    setLoading(true)
    setError('')
    try {
      const [student, studentMemory, studentAnalytics, adapted, studyPlan] = await Promise.all([
        api(`/student/${id}`),
        api(`/memory/${id}`),
        api(`/analytics/${id}`),
        api(`/adapt/${id}`),
        api('/study-plan', { method: 'POST', body: JSON.stringify({ student_id: id }) }),
      ])
      setProfile(student)
      setMemory(studentMemory)
      setAnalytics(studentAnalytics)
      setAdaptation(adapted)
      setPlan(studyPlan.plan || [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [studentId])

  function logout() {
    localStorage.removeItem('prepmate_student_id')
    setStudentId(null)
    setProfile(null)
    setMemory(null)
    setAnalytics(null)
    setAdaptation(null)
    setPlan([])
    setError('')
    setPage('dashboard')
  }

  useEffect(() => {
    const timer = setTimeout(() => refresh(studentId), 0)
    return () => clearTimeout(timer)
  }, [studentId, refresh])

  if (!studentId) {
    return <Onboarding onRegistered={(id) => {
      localStorage.setItem('prepmate_student_id', String(id))
      setStudentId(id)
    }} />
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">P</span><span>PrepMate <b>AI</b></span></div>
        <nav>
          {navItems.map(([key, label]) => (
            <button key={key} className={page === key ? 'nav-item active' : 'nav-item'} onClick={() => setPage(key)}>
              <span>{navIcon(key)}</span>{label}
            </button>
          ))}
        </nav>
        <button className="profile-chip" onClick={() => setPage('profile')}>
          <span className="avatar">{profile?.name?.[0] || 'S'}</span>
          <span><b>{profile?.name || 'Student'}</b><small>{profile?.skill_level || 'Learner'}</small></span>
        </button>
      </aside>

      <main>
        <header className="topbar">
          <div>
            <p className="eyebrow">Placement preparation workspace</p>
            <h1>{navItems.find(([key]) => key === page)?.[1]}</h1>
          </div>
          <div className="topbar-actions">
            <button className="icon-button" title="Refresh data" onClick={() => refresh()}>↻</button>
            <button className="logout-button" onClick={logout}><span aria-hidden="true">↪</span> Log out</button>
          </div>
        </header>

        {error && <div className="alert error">{error}</div>}
        {loading && <div className="loading-line" />}

        {page === 'dashboard' && <Dashboard profile={profile} analytics={analytics} adaptation={adaptation} memory={memory} onNavigate={setPage} />}
        {page === 'profile' && <Profile key={profile?.id || 'profile'} profile={profile} studentId={studentId} onSaved={() => refresh()} />}
        {page === 'plan' && <StudyPlan plan={plan} profile={profile} adaptation={adaptation} />}
        {page === 'interview' && <Interview studentId={studentId} profile={profile} adaptation={adaptation} onComplete={() => refresh()} />}
        {page === 'memory' && <Memory memory={memory} />}
        {page === 'analytics' && <Analytics analytics={analytics} adaptation={adaptation} />}
        {page === 'feedback' && <Feedback studentId={studentId} />}
        {page === 'chat' && <Chat studentId={studentId} />}
      </main>
    </div>
  )
}

function navIcon(key) {
  const icons = { dashboard: '⌂', profile: '◎', plan: '▤', interview: '◎', memory: '◷', analytics: '▥', feedback: '✦', chat: '◌' }
  return icons[key]
}

function Onboarding({ onRegistered }) {
  const [form, setForm] = useState({
    name: '', target_company: '', skill_level: 'Beginner', preferred_language: 'Java',
    placement_goal: '', interview_date: '',
  })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      const response = await fetch(`${API}/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error || 'Unable to register')
      onRegistered(data.student_id)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const set = (key) => (event) => setForm({ ...form, [key]: event.target.value })
  return (
    <div className="onboarding">
      <section className="onboarding-aside">
        <div className="brand light"><span className="brand-mark">P</span><span>PrepMate <b>AI</b></span></div>
        <div><span className="pill">Sidekick AI Agent</span><h2>Prepare smarter.<br />Perform better.</h2><p>A personal placement coach that remembers your progress and adapts every session.</p></div>
      </section>
      <section className="onboarding-form">
        <form onSubmit={submit}>
          <p className="eyebrow">Student onboarding</p><h1>Build your preparation profile</h1>
          {error && <div className="alert error">{error}</div>}
          <label>Student name<input required value={form.name} onChange={set('name')} placeholder="Enter your full name" /></label>
          <div className="form-grid">
            <label>Target company<input required value={form.target_company} onChange={set('target_company')} placeholder="e.g. Infosys" /></label>
            <label>Skill level<select value={form.skill_level} onChange={set('skill_level')}><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select></label>
          </div>
          <div className="form-grid">
            <label>Preferred language<select value={form.preferred_language} onChange={set('preferred_language')}><option>Java</option><option>Python</option><option>C++</option><option>JavaScript</option></select></label>
            <label>Interview date<input required type="date" value={form.interview_date} onChange={set('interview_date')} /></label>
          </div>
          <label>Placement preparation goal<textarea required value={form.placement_goal} onChange={set('placement_goal')} placeholder="e.g. Crack a service-based company technical interview" /></label>
          <button className="primary" disabled={loading}>{loading ? 'Creating profile...' : 'Start preparation'} <span>→</span></button>
        </form>
      </section>
    </div>
  )
}

function Dashboard({ profile, analytics, adaptation, memory, onNavigate }) {
  const stats = [
    ['Practice sessions', analytics?.total_sessions || 0, 'Sessions completed'],
    ['Average score', `${analytics?.average_score || 0}%`, 'Across all attempts'],
    ['Weak topics', analytics?.weak_topics?.length || 0, 'Need focused practice'],
  ]
  return (
    <div className="page">
      <section className="welcome-card">
        <div><p>Welcome back</p><h2>{profile?.name || 'Student'} 👋</h2><span>Target: <b>{profile?.target_company || 'Not set'}</b></span></div>
        <button className="primary" onClick={() => onNavigate('interview')}>Start practice <span>→</span></button>
      </section>
      <div className="stats-grid">{stats.map(([title, value, caption]) => <article className="stat-card" key={title}><p>{title}</p><strong>{value}</strong><small>{caption}</small></article>)}</div>
      <div className="dashboard-grid">
        <section className="card">
          <div className="card-head"><div><p className="eyebrow">Personalised agent</p><h3>Latest recommendations</h3></div></div>
          <p className="recommendation">{adaptation?.recommendation || 'Complete your first mock interview to unlock recommendations.'}</p>
          {adaptation?.comparison && <div className="comparison-mini"><span>First: <b>{adaptation.comparison.first_session.score ?? '—'}%</b></span><span>Latest: <b>{adaptation.comparison.latest_session.score ?? '—'}%</b></span></div>}
        </section>
        <section className="card">
          <div className="card-head"><div><p className="eyebrow">Topic health</p><h3>Strong & weak areas</h3></div></div>
          <TopicPills title="Strong" items={analytics?.strong_topics} type="strong" />
          <TopicPills title="Needs work" items={analytics?.weak_topics} type="weak" />
        </section>
      </div>
      <section className="card">
        <div className="card-head"><div><p className="eyebrow">History</p><h3>Recent practice</h3></div><button className="text-button" onClick={() => onNavigate('memory')}>View memory →</button></div>
        <SessionTable sessions={analytics?.recent_sessions || memory?.previous_sessions?.slice(0, 5) || []} />
      </section>
    </div>
  )
}

function Profile({ profile, studentId, onSaved }) {
  const [form, setForm] = useState(profile || {})
  const [message, setMessage] = useState('')
  const set = (key) => (event) => setForm({ ...form, [key]: event.target.value })
  async function submit(event) {
    event.preventDefault()
    setMessage('')
    try {
      const response = await fetch(`${API}/register`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...form, student_id: studentId }) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error)
      setMessage(data.message)
      onSaved()
    } catch (err) { setMessage(err.message) }
  }
  return (
    <div className="page narrow">
      <form className="card profile-form" onSubmit={submit}>
        {message && <div className="alert">{message}</div>}
        <label>Student name<input required value={form.name || ''} onChange={set('name')} /></label>
        <div className="form-grid"><label>Target company<input required value={form.target_company || ''} onChange={set('target_company')} /></label><label>Skill level<select value={form.skill_level || 'Beginner'} onChange={set('skill_level')}><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select></label></div>
        <div className="form-grid"><label>Preferred language<select value={form.preferred_language || 'Java'} onChange={set('preferred_language')}><option>Java</option><option>Python</option><option>C++</option><option>JavaScript</option></select></label><label>Interview date<input type="date" value={form.interview_date || ''} onChange={set('interview_date')} /></label></div>
        <label>Placement goal<textarea required value={form.placement_goal || ''} onChange={set('placement_goal')} /></label>
        <button className="primary">Save profile</button>
      </form>
    </div>
  )
}

function StudyPlan({ plan, profile, adaptation }) {
  return (
    <div className="page">
      <section className="card plan-summary"><div><p className="eyebrow">Your adaptive roadmap</p><h2>{profile?.target_company || 'Placement'} preparation plan</h2></div><span className="pill">{profile?.skill_level} level</span></section>
      {adaptation?.weak_topics?.length > 0 && <div className="alert">Current focus: {adaptation.weak_topics.join(', ')}</div>}
      <div className="plan-list">{plan.map((item, index) => <article className="plan-item" key={item.topic}><div className="plan-number">{String(index + 1).padStart(2, '0')}</div><div><p className="eyebrow">{item.topic}</p><h3>{item.task}</h3></div><span className={`priority ${item.priority}`}>{item.priority}</span><button className="text-button">Mark practice →</button></article>)}</div>
    </div>
  )
}

function Interview({ studentId, profile, adaptation, onComplete }) {
  const [topic, setTopic] = useState(adaptation?.weak_topics?.[0] || 'Java OOP')
  const [difficulty, setDifficulty] = useState(adaptation?.recommended_difficulty || profile?.skill_level || 'Beginner')
  const [question, setQuestion] = useState(null)
  const [answer, setAnswer] = useState('')
  const [evaluation, setEvaluation] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function generate() {
    setLoading(true); setError(''); setEvaluation(null); setAnswer('')
    try {
      const response = await fetch(`${API}/generate-question`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ student_id: studentId, topic, difficulty, target_company: profile?.target_company }) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error)
      setQuestion(data)
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }

  async function submit() {
    if (!answer.trim()) return setError('Write an answer before submitting.')
    setLoading(true); setError('')
    try {
      const response = await fetch(`${API}/evaluate-answer`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ student_id: studentId, topic, difficulty, question: question.question, answer }) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error)
      setEvaluation(data.evaluation)
      onComplete()
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }

  return (
    <div className="page">
      <div className="interview-layout">
        <aside className="card interview-controls"><p className="eyebrow">Question setup</p><label>Technical topic<select value={topic} onChange={(e) => setTopic(e.target.value)}>{['Java OOP','Data Structures','Algorithms','Database and SQL','Operating Systems','Networking'].map(v => <option key={v}>{v}</option>)}</select></label><label>Difficulty<select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select></label><button className="primary" onClick={generate} disabled={loading}>{loading ? 'Preparing...' : 'Generate question'} <span>→</span></button>{adaptation?.weak_topics?.length > 0 && <div className="focus-note"><b>Adaptive focus</b><p>Practising weaker topics at a suitable difficulty.</p></div>}</aside>
        <section className="card answer-area">
          {error && <div className="alert error">{error}</div>}
          {!question && <div className="empty-state"><span>◎</span><h3>Your interview question will appear here</h3><p>Choose a topic and generate a personalised question.</p></div>}
          {question && <>
            <div className="question-header"><span className="pill">{topic}</span><span className="source">{question.source === 'local' ? 'Local fallback' : `${question.source} generated`}</span></div>
            <h2>{question.question}</h2>
            <textarea className="answer-box" value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Type your interview answer here..." />
            <button className="primary" onClick={submit} disabled={loading || !!evaluation}>{loading ? 'Evaluating...' : 'Submit answer'} <span>→</span></button>
          </>}
        </section>
      </div>
      {evaluation && <section className="card evaluation"><div className="score-ring" style={{ '--score': `${evaluation.score * 3.6}deg` }}><strong>{evaluation.score}</strong><span>/100</span></div><div className="evaluation-content"><p className="eyebrow">Evaluation · {evaluation.source === 'local' ? 'Local fallback' : evaluation.source}</p><h3>{evaluation.score >= 75 ? 'Strong answer' : evaluation.score >= 60 ? 'Good foundation' : 'Needs focused practice'}</h3><DetailList title="What went well" items={evaluation.strengths} /><DetailList title="Missing or incorrect" items={evaluation.missing} /><DetailList title="Suggestions" items={evaluation.suggestions} /><div className="improved-answer"><b>Improved interview-ready answer</b><p>{evaluation.improved_answer}</p></div></div></section>}
    </div>
  )
}

function Memory({ memory }) {
  const sessions = memory?.previous_sessions || []
  return (
    <div className="page">
      <section className="memory-summary"><TopicPills title="Strong topics" items={memory?.strong_topics} type="strong" /><TopicPills title="Weak topics" items={memory?.weak_topics} type="weak" /></section>
      <section className="card"><div className="card-head"><div><p className="eyebrow">Persistent memory</p><h3>Previous practice sessions</h3></div></div><SessionTable sessions={sessions} expanded /></section>
    </div>
  )
}

function Analytics({ analytics, adaptation }) {
  const comparison = adaptation?.comparison
  return (
    <div className="page">
      <div className="stats-grid"><article className="stat-card"><p>Average score</p><strong>{analytics?.average_score || 0}%</strong></article><article className="stat-card"><p>Total sessions</p><strong>{analytics?.total_sessions || 0}</strong></article><article className="stat-card"><p>Improvement</p><strong>{comparison?.improvement != null ? `${comparison.improvement >= 0 ? '+' : ''}${comparison.improvement}%` : '—'}</strong></article></div>
      <div className="analytics-grid"><section className="card"><p className="eyebrow">Topic scores</p><h3>Performance by topic</h3>{Object.entries(analytics?.topic_scores || {}).map(([topic, score]) => <div className="progress-row" key={topic}><div><span>{topic}</span><b>{score}%</b></div><div className="progress"><span style={{ width: `${score}%` }} /></div></div>)}</section><section className="card"><p className="eyebrow">Adaptive comparison</p><h3>How the agent changed</h3>{comparison ? <><div className="comparison"><div><small>First session</small><strong>{comparison.first_session.score ?? '—'}%</strong><span>{comparison.first_session.topic || 'Not started'}</span></div><div><small>Latest session</small><strong>{comparison.latest_session.score ?? '—'}%</strong><span>{comparison.latest_session.topic || 'Not started'}</span></div></div><p className="recommendation">{comparison.behaviour_change}</p></> : <p>No practice sessions yet.</p>}</section></div>
    </div>
  )
}

function Feedback({ studentId }) {
  const [category, setCategory] = useState('Explain in simpler language')
  const [comments, setComments] = useState('')
  const [message, setMessage] = useState('')
  async function submit(event) {
    event.preventDefault()
    setMessage('')
    try {
      const response = await fetch(`${API}/feedback`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ student_id: studentId, category, comments }) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error)
      setMessage(data.message); setComments('')
    } catch (err) { setMessage(err.message) }
  }
  return <div className="page narrow"><form className="card feedback-form" onSubmit={submit}><p className="eyebrow">Improve the sidekick</p><h2>What should change next?</h2>{message && <div className="alert">{message}</div>}<div className="feedback-options">{['Questions are too difficult','Explain in simpler language','Give more coding questions','Focus more on my weak topics'].map(option => <button type="button" key={option} className={category === option ? 'feedback-option active' : 'feedback-option'} onClick={() => setCategory(option)}>{option}</button>)}</div><label>Additional feedback<textarea value={comments} onChange={(e) => setComments(e.target.value)} placeholder="Tell PrepMate how to adapt..." required /></label><button className="primary">Save feedback <span>→</span></button></form></div>
}

function Chat({ studentId }) {
  const [messages, setMessages] = useState([{ role: 'assistant', content: 'Hi! I’m PrepMate AI. Ask me a placement or interview question.' }])
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  async function send(event) {
    event.preventDefault()
    if (!message.trim()) return
    const current = message
    setMessages(items => [...items, { role: 'user', content: current }])
    setMessage(''); setLoading(true)
    try {
      const response = await fetch(`${API}/chat`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ student_id: studentId, message: current }) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error)
      setMessages(items => [...items, { role: 'assistant', content: data.response, source: data.source }])
    } catch (err) { setMessages(items => [...items, { role: 'assistant', content: err.message }]) } finally { setLoading(false) }
  }
  return <div className="page narrow"><section className="card chat-panel"><div className="chat-messages">{messages.map((item, index) => <div className={`chat-message ${item.role}`} key={index}><span>{item.role === 'assistant' ? 'P' : 'You'}</span><div><p>{item.content}</p>{item.source && <small>{item.source === 'local' ? 'Local fallback response' : `${item.source} response`}</small>}</div></div>)}</div><form className="chat-input" onSubmit={send}><input value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Ask about interviews, topics or your study plan..." /><button disabled={loading}>→</button></form></section></div>
}

function TopicPills({ title, items, type }) {
  return <div className="topic-section"><p>{title}</p><div>{items?.length ? items.map(item => <span className={`topic-pill ${type}`} key={item}>{item}</span>) : <span className="muted">Not identified yet</span>}</div></div>
}

function SessionTable({ sessions, expanded = false }) {
  if (!sessions.length) return <div className="empty-table">No practice sessions yet.</div>
  return <div className="session-table">{sessions.map((session) => <article key={session.id}><div><span className="topic-dot" /><div><b>{session.topic}</b>{expanded && <small>{session.question}</small>}</div></div><div className="session-score"><strong>{session.score ?? '—'}%</strong><small>{session.difficulty || 'Adaptive'}</small></div></article>)}</div>
}

function DetailList({ title, items }) {
  if (!items?.length) return null
  return <div className="detail-list"><b>{title}</b><ul>{items.map((item, index) => <li key={index}>{item}</li>)}</ul></div>
}

export default App
