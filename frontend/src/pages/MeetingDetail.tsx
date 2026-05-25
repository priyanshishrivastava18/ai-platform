import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { FiArrowLeft, FiSend, FiLoader, FiMic, FiMicOff, FiWifi, FiWifiOff } from 'react-icons/fi';

const API_BASE_URL = "http://127.0.0.1:5000";

interface Meeting {
  id: string;
  title: string;
  status: string;
  created_at: string;
  ended_at: string | null;
  duration_seconds: number;
}

interface TranscriptSegment {
  id?: string;
  speaker: string;
  text: string;
  timestamp: string;
}

interface Summary {
  meeting_id: string;
  summary: string;
  key_points: string[];
  action_items: Array<{ item: string; owner: string }>;
}

interface MeetingDetailProps {
  userId: string;
}

const MeetingDetail: React.FC<MeetingDetailProps> = ({ userId }) => {
  const { meetingId } = useParams<{ meetingId: string }>();
  const navigate = useNavigate();
  const wsRef = useRef<WebSocket | null>(null);
  const transcriptEndRef = useRef<HTMLDivElement>(null);

  const [meeting, setMeeting] = useState<Meeting | null>(null);
  const [segments, setSegments] = useState<TranscriptSegment[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(true);
  const [wsStatus, setWsStatus] = useState<'disconnected' | 'connecting' | 'connected'>('disconnected');
  const [isRecording, setIsRecording] = useState(false);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [reportEmail, setReportEmail] = useState('');
  const [elapsed, setElapsed] = useState(0);

  // Fetch meeting details
  useEffect(() => {
    if (meetingId) {
      fetchMeetingDetails();
      const interval = setInterval(fetchMeetingDetails, 5000);
      return () => clearInterval(interval);
    }
  }, [meetingId]);

  // Auto-connect WebSocket for active meetings
  useEffect(() => {
    if (meeting?.status === 'active' && meetingId) {
      connectWebSocket();
    }
    return () => { wsRef.current?.close(); };
  }, [meeting?.status]);

  // Timer for active meetings
  useEffect(() => {
    if (meeting?.status !== 'active') return;
    const start = new Date(meeting.created_at).getTime();
    const timer = setInterval(() => {
      setElapsed(Math.floor((Date.now() - start) / 1000));
    }, 1000);
    return () => clearInterval(timer);
  }, [meeting]);

  // Auto-scroll transcript
  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [segments]);

  const fetchMeetingDetails = async () => {
    try {
      const [meetingRes, transcriptRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/api/meetings/${meetingId}`),
        axios.get(`${API_BASE_URL}/api/meetings/${meetingId}/transcript`).catch(() => null),
      ]);
      setMeeting(meetingRes.data);

      if (transcriptRes?.data?.segments) {
        setSegments(transcriptRes.data.segments.map((s: any) => ({
          speaker: s.speaker || 'Unknown',
          text: s.text,
          timestamp: s.timestamp || '',
        })));
      }

      try {
        const summaryRes = await axios.get(`${API_BASE_URL}/api/meetings/${meetingId}/summary`);
        setSummary(summaryRes.data);
      } catch {}

      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch meeting:', error);
      setLoading(false);
    }
  };

  const connectWebSocket = () => {
    if (!meetingId || wsRef.current?.readyState === WebSocket.OPEN) return;
    setWsStatus('connecting');

    const ws = new WebSocket(`ws://127.0.0.1:5000/ws/meeting/${meetingId}`);
    wsRef.current = ws;

    ws.onopen = () => {
      setWsStatus('connected');
      setIsRecording(true);
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'transcript') {
        setSegments(prev => [...prev, {
          id: data.id,
          speaker: data.speaker || 'Unknown',
          text: data.text,
          timestamp: data.timestamp,
        }]);
      }
    };

    ws.onerror = () => setWsStatus('disconnected');
    ws.onclose = () => {
      setWsStatus('disconnected');
      setIsRecording(false);
    };
  };

  const endMeeting = async () => {
    try {
      await axios.post(`${API_BASE_URL}/api/meetings/${meetingId}/end`);
      wsRef.current?.close();
      setIsRecording(false);
      fetchMeetingDetails();
    } catch (error) {
      alert('Failed to end meeting');
    }
  };

  const generateReport = async () => {
    if (!reportEmail.trim()) { alert('Enter an email'); return; }
    setGeneratingReport(true);
    try {
      await axios.post(`${API_BASE_URL}/api/meetings/${meetingId}/generate-report`, null, {
        params: { recipients: [reportEmail] },
      });
      alert('Report generated!');
      setReportEmail('');
      fetchMeetingDetails();
    } catch { alert('Failed to generate report'); }
    finally { setGeneratingReport(false); }
  };

  const formatTime = (s: number) => {
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = s % 60;
    if (h > 0) return `${h}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`;
    return `${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`;
  };

  if (loading) return <div className="loading"><FiLoader style={{ animation: 'spin 1s linear infinite', fontSize: '2rem' }} /><p>Loading meeting...</p></div>;
  if (!meeting) return <div className="meeting-detail"><p>Meeting not found</p><button className="btn btn-primary" onClick={() => navigate('/')}>Back</button></div>;

  return (
    <div className="meeting-detail">
      {/* Header */}
      <div className="meeting-header">
        <button className="btn btn-secondary" onClick={() => navigate('/')} style={{ marginBottom: '1rem' }}>
          <FiArrowLeft /> Back
        </button>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <h1>{meeting.title}</h1>
            <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.5rem', flexWrap: 'wrap' }}>
              <span className={`status ${meeting.status}`}>{meeting.status}</span>
              {meeting.status === 'active' && (
                <span className="live-indicator">
                  <span className="live-dot"></span>
                  LIVE · {formatTime(elapsed)}
                </span>
              )}
            </div>
          </div>

          {meeting.status === 'active' && (
            <button className="btn btn-danger" onClick={endMeeting}>
              <FiMicOff /> End Meeting
            </button>
          )}
        </div>

        <div className="meeting-info">
          <div className="info-item">
            <label>Started</label>
            <p>{new Date(meeting.created_at).toLocaleString()}</p>
          </div>
          {meeting.ended_at && (
            <div className="info-item">
              <label>Ended</label>
              <p>{new Date(meeting.ended_at).toLocaleString()}</p>
            </div>
          )}
          <div className="info-item">
            <label>Duration</label>
            <p>{formatTime(meeting.status === 'active' ? elapsed : meeting.duration_seconds)}</p>
          </div>
          <div className="info-item">
            <label>Segments</label>
            <p>{segments.length}</p>
          </div>
        </div>
      </div>

      {/* Connection Status */}
      {meeting.status === 'active' && (
        <div className="connection-bar">
          <span className={`connection-dot ${wsStatus}`}></span>
          <span>
            {wsStatus === 'connected' && 'Connected — receiving live transcript'}
            {wsStatus === 'connecting' && 'Connecting to meeting stream...'}
            {wsStatus === 'disconnected' && 'Disconnected'}
          </span>
          {wsStatus === 'disconnected' && (
            <button className="btn btn-primary" onClick={connectWebSocket} style={{ marginLeft: 'auto', padding: '0.4rem 0.8rem', fontSize: '0.8rem' }}>
              <FiWifi /> Reconnect
            </button>
          )}
        </div>
      )}

      {/* Live Transcript */}
      <div className="transcript-section">
        <h3 className="section-title">
          {meeting.status === 'active' ? <><FiMic /> Live Transcript</> : 'Transcript'}
        </h3>

        {segments.length === 0 ? (
          <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>
            {meeting.status === 'active'
              ? 'Waiting for audio... Start speaking in your meeting (Teams, Zoom, Meet)'
              : 'No transcript available'}
          </div>
        ) : (
          <div className="transcript-text" style={{ maxHeight: '500px' }}>
            {segments.map((seg, i) => (
              <div key={i} className="transcript-segment">
                <div className="speaker">{seg.speaker}</div>
                <div className="text">{seg.text}</div>
                {seg.timestamp && <div className="time">{new Date(seg.timestamp).toLocaleTimeString()}</div>}
              </div>
            ))}
            <div ref={transcriptEndRef} />
          </div>
        )}
      </div>

      {/* Summary */}
      {summary && (
        <div className="summary-section">
          <h3 className="section-title">Meeting Summary</h3>

          <div style={{ marginBottom: '1.5rem' }}>
            <h4 style={{ color: 'var(--text-secondary)', marginBottom: '0.5rem', fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Executive Summary</h4>
            <p className="summary-text">{summary.summary}</p>
          </div>

          {summary.key_points?.length > 0 && (
            <div style={{ marginBottom: '1.5rem' }}>
              <h4 style={{ color: 'var(--text-secondary)', marginBottom: '0.5rem', fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Key Points</h4>
              <ul className="key-points">
                {summary.key_points.map((p, i) => <li key={i}>{p}</li>)}
              </ul>
            </div>
          )}

          {summary.action_items?.length > 0 && (
            <div>
              <h4 style={{ color: 'var(--text-secondary)', marginBottom: '0.5rem', fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Action Items</h4>
              <ul className="action-items">
                {summary.action_items.map((a, i) => <li key={i}><strong>{a.owner}:</strong> {a.item}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Generate Report */}
      {meeting.status === 'completed' && !summary && (
        <div className="summary-section">
          <h3 className="section-title">Generate Report</h3>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '0.75rem' }}>
            Generate an AI summary and send it via email.
          </p>
          <div className="report-form">
            <input
              type="email"
              placeholder="recipient@email.com"
              value={reportEmail}
              onChange={(e) => setReportEmail(e.target.value)}
            />
            <button className="btn btn-primary" onClick={generateReport} disabled={generatingReport}>
              {generatingReport ? <><FiLoader style={{ animation: 'spin 1s linear infinite' }} /> Generating...</> : <><FiSend /> Generate & Send</>}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default MeetingDetail;
