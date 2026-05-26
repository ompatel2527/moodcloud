import { useEffect, useMemo, useState } from 'react';

const DEFAULT_API_BASE = 'http://127.0.0.1:8000';
const MOOD_OPTIONS = ['stressed', 'anxious', 'overwhelmed', 'tired', 'sad', 'low', 'distracted', 'calm'];

function Section({ title, subtitle, right, children }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <h2>{title}</h2>
          {subtitle ? <p>{subtitle}</p> : null}
        </div>
        {right}
      </div>
      {children}
    </section>
  );
}

function StatCard({ label, value, hint }) {
  return (
    <div className="stat-card">
      <span>{label}</span>
      <strong>{value ?? '—'}</strong>
      {hint ? <small>{hint}</small> : null}
    </div>
  );
}

function Pill({ children }) {
  return <span className="pill">{children}</span>;
}

function App() {
  const [apiBase, setApiBase] = useState(localStorage.getItem('moodcloud_api_base') || DEFAULT_API_BASE);
  const [dashboard, setDashboard] = useState(null);
  const [recentMoods, setRecentMoods] = useState([]);
  const [journalEntries, setJournalEntries] = useState([]);
  const [isLoadingDashboard, setIsLoadingDashboard] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [checkinResult, setCheckinResult] = useState(null);
  const [feedbackState, setFeedbackState] = useState({});
  const [form, setForm] = useState({
    mood: 'stressed',
    stress_level: 4,
    energy_level: 2,
    note: '',
    suggestion_limit: 3,
  });

  useEffect(() => {
    localStorage.setItem('moodcloud_api_base', apiBase);
  }, [apiBase]);

  async function fetchJson(path, options = {}) {
    const response = await fetch(`${apiBase}${path}`, {
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      ...options,
    });

    if (!response.ok) {
      let message = `Request failed: ${response.status}`;
      try {
        const payload = await response.json();
        message = payload.detail || payload.message || message;
      } catch {
        // ignore parsing error
      }
      throw new Error(message);
    }

    return response.json();
  }

  async function loadDashboard() {
    setIsLoadingDashboard(true);
    setError('');
    try {
      const [dashboardData, moodsData, journalData] = await Promise.all([
        fetchJson('/dashboard'),
        fetchJson('/moods/recent?limit=20'),
        fetchJson('/journal'),
      ]);
      setDashboard(dashboardData);
      setRecentMoods(moodsData.entries || []);
      setJournalEntries(journalData.entries || []);
    } catch (err) {
      setError(err.message || 'Failed to load MoodCloud data.');
    } finally {
      setIsLoadingDashboard(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  const summary = dashboard?.summary;
  const dailyTrends = dashboard?.daily_trends || [];
  const interventionEffectiveness = dashboard?.intervention_effectiveness || [];
  const timeOfDayPatterns = dashboard?.time_of_day_patterns || {};

  const moodCountRows = useMemo(() => {
    const entries = Object.entries(summary?.mood_counts || {});
    return entries.sort((a, b) => b[1] - a[1]);
  }, [summary]);

  const maxTrendEntries = useMemo(() => {
    if (!dailyTrends.length) return 1;
    return Math.max(...dailyTrends.map((item) => item.entries || 0), 1);
  }, [dailyTrends]);

  function updateForm(key, value) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function handleCheckin(event) {
    event.preventDefault();
    setIsSubmitting(true);
    setError('');
    setCheckinResult(null);

    try {
      const result = await fetchJson('/checkin', {
        method: 'POST',
        body: JSON.stringify({
          ...form,
          stress_level: Number(form.stress_level),
          energy_level: Number(form.energy_level),
          suggestion_limit: Number(form.suggestion_limit),
          note: form.note.trim() || null,
        }),
      });
      setCheckinResult(result);
      await loadDashboard();
    } catch (err) {
      setError(err.message || 'Failed to submit check-in.');
    } finally {
      setIsSubmitting(false);
    }
  }

  async function sendFeedback(logId, payload) {
    setFeedbackState((prev) => ({ ...prev, [logId]: { loading: true } }));
    setError('');

    try {
      await fetchJson('/feedback', {
        method: 'POST',
        body: JSON.stringify({
          intervention_log_id: logId,
          selected: true,
          ...payload,
        }),
      });
      setFeedbackState((prev) => ({
        ...prev,
        [logId]: { loading: false, saved: true, payload },
      }));
      await loadDashboard();
    } catch (err) {
      setFeedbackState((prev) => ({ ...prev, [logId]: { loading: false, error: err.message } }));
      setError(err.message || 'Failed to save feedback.');
    }
  }

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">MoodCloud</p>
          <h1>External dashboard for your mood tracker and suggestion engine</h1>
          <p className="hero-copy">
            This UI talks directly to your FastAPI backend and lets you showcase check-ins,
            suggestions, intervention feedback, journal reflections, and analytics in one place.
          </p>
        </div>

        <div className="api-card">
          <label htmlFor="apiBase">API base URL</label>
          <input
            id="apiBase"
            value={apiBase}
            onChange={(event) => setApiBase(event.target.value)}
            placeholder="http://127.0.0.1:8000"
          />
          <div className="api-actions">
            <button type="button" className="secondary" onClick={loadDashboard}>
              Refresh data
            </button>
          </div>
          <small>Make sure your backend is running with <code>uvicorn api:app --reload</code>.</small>
        </div>
      </header>

      {error ? <div className="banner error">{error}</div> : null}

      <div className="layout-grid">
        <div className="left-column">
          <Section
            title="New mood check-in"
            subtitle="Submit a fresh mood entry and get personalized suggestions back from your API."
          >
            <form className="checkin-form" onSubmit={handleCheckin}>
              <div className="field-grid">
                <label>
                  <span>Mood</span>
                  <select value={form.mood} onChange={(e) => updateForm('mood', e.target.value)}>
                    {MOOD_OPTIONS.map((mood) => (
                      <option key={mood} value={mood}>
                        {mood}
                      </option>
                    ))}
                  </select>
                </label>

                <label>
                  <span>Stress level</span>
                  <input
                    type="number"
                    min="1"
                    max="5"
                    value={form.stress_level}
                    onChange={(e) => updateForm('stress_level', e.target.value)}
                  />
                </label>

                <label>
                  <span>Energy level</span>
                  <input
                    type="number"
                    min="1"
                    max="5"
                    value={form.energy_level}
                    onChange={(e) => updateForm('energy_level', e.target.value)}
                  />
                </label>

                <label>
                  <span>Suggestion count</span>
                  <input
                    type="number"
                    min="1"
                    max="10"
                    value={form.suggestion_limit}
                    onChange={(e) => updateForm('suggestion_limit', e.target.value)}
                  />
                </label>
              </div>

              <label>
                <span>Optional note</span>
                <textarea
                  rows="4"
                  value={form.note}
                  onChange={(e) => updateForm('note', e.target.value)}
                  placeholder="What happened today?"
                />
              </label>

              <div className="button-row">
                <button type="submit" disabled={isSubmitting}>
                  {isSubmitting ? 'Submitting...' : 'Create check-in'}
                </button>
              </div>
            </form>
          </Section>

          <Section
            title="Personalized suggestions"
            subtitle="These cards appear after a check-in. Each card can immediately send feedback to your backend."
          >
            {!checkinResult ? (
              <div className="empty-state">Submit a check-in to see suggestion cards here.</div>
            ) : (
              <div className="suggestion-grid">
                {checkinResult.suggestions.map((suggestion) => {
                  const fb = feedbackState[suggestion.intervention_log_id] || {};
                  return (
                    <article key={suggestion.intervention_log_id} className="suggestion-card">
                      <div className="suggestion-top">
                        <div>
                          <h3>{suggestion.label}</h3>
                          <p>{suggestion.description}</p>
                        </div>
                        <Pill>{suggestion.category}</Pill>
                      </div>

                      <div className="meta-grid">
                        <div>
                          <span>Rule score</span>
                          <strong>{suggestion.score}</strong>
                        </div>
                        <div>
                          <span>Personalized score</span>
                          <strong>{suggestion.personalized_score}</strong>
                        </div>
                        <div>
                          <span>Helpful before</span>
                          <strong>{suggestion.historical_helpful_count}</strong>
                        </div>
                        <div>
                          <span>Selected before</span>
                          <strong>{suggestion.historical_selected_count}</strong>
                        </div>
                      </div>

                      <div className="button-row wrap">
                        <button
                          type="button"
                          onClick={() =>
                            sendFeedback(suggestion.intervention_log_id, {
                              helpful: true,
                              completed: true,
                              duration_seconds: 300,
                            })
                          }
                          disabled={fb.loading}
                        >
                          Helpful + completed
                        </button>
                        <button
                          type="button"
                          className="secondary"
                          onClick={() =>
                            sendFeedback(suggestion.intervention_log_id, {
                              helpful: false,
                              completed: false,
                            })
                          }
                          disabled={fb.loading}
                        >
                          Not helpful
                        </button>
                        {suggestion.name === 'journal_prompt' ? (
                          <button
                            type="button"
                            className="ghost"
                            onClick={() => {
                              const text = window.prompt('Write your journal reflection:');
                              if (text && text.trim()) {
                                sendFeedback(suggestion.intervention_log_id, {
                                  helpful: true,
                                  completed: true,
                                  journal_prompt_text: text.trim(),
                                });
                              }
                            }}
                            disabled={fb.loading}
                          >
                            Save reflection
                          </button>
                        ) : null}
                      </div>

                      {fb.saved ? <div className="success-note">Feedback saved.</div> : null}
                      {fb.error ? <div className="error-note">{fb.error}</div> : null}
                    </article>
                  );
                })}
              </div>
            )}
          </Section>

          <Section
            title="Recent mood entries"
            subtitle="A live feed of the last 20 check-ins from your SQLite database."
          >
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>Mood</th>
                    <th>Stress</th>
                    <th>Energy</th>
                    <th>Note</th>
                  </tr>
                </thead>
                <tbody>
                  {recentMoods.length ? (
                    recentMoods.map((entry) => (
                      <tr key={entry.id}>
                        <td>{entry.timestamp}</td>
                        <td>{entry.mood}</td>
                        <td>{entry.stress_level}</td>
                        <td>{entry.energy_level}</td>
                        <td>{entry.note || '—'}</td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan="5" className="empty-cell">No mood entries yet.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Section>
        </div>

        <div className="right-column">
          <Section
            title="Snapshot"
            subtitle="High-level stats pulled from /dashboard and /analytics/summary."
            right={isLoadingDashboard ? <Pill>Loading</Pill> : <Pill>Live</Pill>}
          >
            <div className="stats-grid">
              <StatCard label="Total check-ins" value={summary?.total_entries} />
              <StatCard label="Most common mood" value={summary?.most_common_mood} />
              <StatCard label="Average stress" value={summary?.average_stress} />
              <StatCard label="Average energy" value={summary?.average_energy} />
            </div>

            <div className="chip-list">
              {moodCountRows.length ? (
                moodCountRows.map(([mood, count]) => <Pill key={mood}>{mood}: {count}</Pill>)
              ) : (
                <span className="muted">No mood counts yet.</span>
              )}
            </div>
          </Section>

          <Section
            title="Daily mood trends"
            subtitle="A compact visual showing activity volume, average stress, average energy, and top mood by day."
          >
            <div className="trend-list">
              {dailyTrends.length ? (
                dailyTrends.map((item) => (
                  <div key={item.date} className="trend-row">
                    <div className="trend-copy">
                      <strong>{item.date}</strong>
                      <small>
                        top mood: {item.top_mood} · stress {item.average_stress} · energy {item.average_energy}
                      </small>
                    </div>
                    <div className="trend-bar-wrap">
                      <div
                        className="trend-bar"
                        style={{ width: `${(item.entries / maxTrendEntries) * 100}%` }}
                        title={`${item.entries} entries`}
                      />
                    </div>
                    <span className="trend-value">{item.entries}</span>
                  </div>
                ))
              ) : (
                <div className="empty-state">No trend data yet.</div>
              )}
            </div>
          </Section>

          <Section
            title="Intervention effectiveness"
            subtitle="This is the strongest showcase section for your recommendation engine."
          >
            <div className="table-wrap compact">
              <table>
                <thead>
                  <tr>
                    <th>Suggestion</th>
                    <th>Shown</th>
                    <th>Selected</th>
                    <th>Helpful %</th>
                    <th>Completed %</th>
                  </tr>
                </thead>
                <tbody>
                  {interventionEffectiveness.length ? (
                    interventionEffectiveness.map((item) => (
                      <tr key={item.suggestion_name}>
                        <td>{item.suggestion_name}</td>
                        <td>{item.times_shown}</td>
                        <td>{item.times_selected}</td>
                        <td>{item.helpful_rate_percent}</td>
                        <td>{item.completion_rate_percent}</td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan="5" className="empty-cell">No intervention data yet.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Section>

          <Section
            title="Time-of-day patterns"
            subtitle="Helps explain when certain moods are showing up."
          >
            <div className="pattern-grid">
              {Object.keys(timeOfDayPatterns).length ? (
                Object.entries(timeOfDayPatterns).map(([bucket, counts]) => (
                  <div key={bucket} className="pattern-card">
                    <h3>{bucket}</h3>
                    <div className="chip-list">
                      {Object.entries(counts).map(([mood, count]) => (
                        <Pill key={`${bucket}-${mood}`}>{mood}: {count}</Pill>
                      ))}
                    </div>
                  </div>
                ))
              ) : (
                <div className="empty-state">No time-of-day pattern data yet.</div>
              )}
            </div>
          </Section>

          <Section
            title="Journal reflections"
            subtitle="Entries saved through the journal prompt or copied from notes."
          >
            <div className="journal-list">
              {journalEntries.length ? (
                journalEntries.map((entry) => (
                  <article key={entry.id} className="journal-card">
                    <div className="journal-head">
                      <strong>{entry.mood}</strong>
                      <span>{entry.timestamp}</span>
                    </div>
                    <p>{entry.journal_prompt_text}</p>
                    <small>
                      suggestion: {entry.suggestion_name} · stress {entry.stress_level} · energy {entry.energy_level}
                    </small>
                  </article>
                ))
              ) : (
                <div className="empty-state">No journal entries yet.</div>
              )}
            </div>
          </Section>
        </div>
      </div>
    </div>
  );
}

export default App;
