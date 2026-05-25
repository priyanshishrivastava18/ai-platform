// import React, { useState, useEffect } from 'react';
// import { useNavigate } from 'react-router-dom';
// import axios from 'axios';
// import { FiPlay, FiClock, FiCheckCircle } from 'react-icons/fi';
// import { formatDistanceToNow } from 'date-fns';

// interface Meeting {
//   id: string;
//   title: string;
//   status: 'active' | 'completed' | 'archived';
//   created_at: string;
//   duration_seconds: number;
// }

// interface DashboardProps {
//   userId: string;
// }

// // Declare minimal "process" shape to avoid TS errors in browser build when
// // @types/node is not installed.
// declare const process: { env?: { REACT_APP_API_URL?: string } } | undefined;

// const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// const Dashboard: React.FC<DashboardProps> = ({ userId }) => {
//   const navigate = useNavigate();
//   const [meetings, setMeetings] = useState<Meeting[]>([]);
//   const [newMeetingTitle, setNewMeetingTitle] = useState('');
//   const [loading, setLoading] = useState(false);

//   useEffect(() => {
//     fetchMeetings();
//     const interval = setInterval(fetchMeetings, 5000);
//     return () => clearInterval(interval);
//   }, [userId]);

//   const fetchMeetings = async () => {
//     try {
//       const response = await axios.get(`${API_BASE_URL}/api/meetings?user_id=${userId}`);
//       setMeetings(response.data);
//     } catch (error) {
//       console.error('Failed to fetch meetings:', error);
//     }
//   };

//   const startMeeting = async () => {
//     if (!newMeetingTitle.trim()) {
//       alert('Please enter a meeting title');
//       return;
//     }

//     setLoading(true);
//     try {
//       const response = await axios.post(`${API_BASE_URL}/api/meetings/start`, null, {
//         params: {
//           title: newMeetingTitle,
//           user_id: userId
//         }
//       });
      
//       setNewMeetingTitle('');
//       navigate(`/meeting/${response.data.meeting_id}`);
//     } catch (error) {
//       console.error('Failed to start meeting:', error);
//       alert('Failed to start meeting');
//     } finally {
//       setLoading(false);
//     }
//   };

//   return (
//     <div className="dashboard">
//       <div className="dashboard-header">
//         <h2>Meetings Dashboard</h2>
//         <div className="start-meeting">
//           <input
//             type="text"
//             placeholder="Enter meeting title..."
//             value={newMeetingTitle}
//             onChange={(e) => setNewMeetingTitle(e.target.value)}
//             onKeyPress={(e) => e.key === 'Enter' && startMeeting()}
//           />
//           <button className="btn btn-primary" onClick={startMeeting} disabled={loading}>
//             <FiPlay style={{ marginRight: '0.5rem' }} />
//             {loading ? 'Starting...' : 'Start Meeting'}
//           </button>
//         </div>
//       </div>

//       {meetings.length === 0 ? (
//         <div className="empty-state">
//           <p>No meetings yet. Start one to begin capturing and analyzing meetings!</p>
//         </div>
//       ) : (
//         <div className="meetings-list">
//           {meetings.map((meeting) => (
//             <div
//               key={meeting.id}
//               className="meeting-card"
//               onClick={() => navigate(`/meeting/${meeting.id}`)}
//             >
//               <div className={`status ${meeting.status}`}>
//                 {meeting.status === 'active' ? (
//                   <>
//                     <FiPlay style={{ marginRight: '0.25rem' }} />
//                     Active
//                   </>
//                 ) : (
//                   <>
//                     <FiCheckCircle style={{ marginRight: '0.25rem' }} />
//                     Completed
//                   </>
//                 )}
//               </div>

//               <h3>{meeting.title}</h3>
//               <p style={{ color: '#999', fontSize: '0.9rem' }}>
//                 {formatDistanceToNow(new Date(meeting.created_at), { addSuffix: true })}
//               </p>

//               {meeting.duration_seconds > 0 && (
//                 <p>
//                   <FiClock style={{ marginRight: '0.5rem' }} />
//                   {Math.floor(meeting.duration_seconds / 60)}m {meeting.duration_seconds % 60}s
//                 </p>
//               )}
//             </div>
//           ))}
//         </div>
//       )}
//     </div>
//   );
// };

// export default Dashboard;
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { FiPlay, FiClock, FiCheckCircle } from 'react-icons/fi';
import { formatDistanceToNow } from 'date-fns';

interface Meeting {
  id: string;
  title: string;
  status: 'active' | 'completed' | 'archived';
  created_at: string;
  duration_seconds: number;
}

interface DashboardProps {
  userId: string;
}

/**
 * Safe API base URL fallback
 * Works even if process.env is not defined in frontend build
 */
// const API_BASE_URL =
//   (typeof process !== 'undefined' &&
//     process.env &&
//     process.env.REACT_APP_API_URL) ||
//   'http://localhost:8000';
const API_BASE_URL = "http://127.0.0.1:5000";

const Dashboard: React.FC<DashboardProps> = ({ userId }) => {
  const navigate = useNavigate();

  const [meetings, setMeetings] = useState<Meeting[]>([]);
  const [newMeetingTitle, setNewMeetingTitle] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchMeetings();

    const interval = setInterval(fetchMeetings, 5000);
    return () => clearInterval(interval);
  }, [userId]);

  const fetchMeetings = async () => {
    try {
      const res = await axios.get<Meeting[]>(
        `${API_BASE_URL}/api/meetings`,
        {
          params: { user_id: userId },
        }
      );

      setMeetings(res.data || []);
    } catch (error) {
      console.error('Failed to fetch meetings:', error);
    }
  };

  const startMeeting = async () => {
    if (!newMeetingTitle.trim()) {
      alert('Please enter a meeting title');
      return;
    }

    setLoading(true);

    try {
      const res = await axios.post(
        `${API_BASE_URL}/api/meetings/start`,
        null,
        {
          params: {
            title: newMeetingTitle,
            user_id: userId,
          },
        }
      );

      setNewMeetingTitle('');

      if (res.data?.meeting_id) {
        navigate(`/meeting/${res.data.meeting_id}`);
      }
    } catch (error) {
      console.error('Failed to start meeting:', error);
      alert('Failed to start meeting');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      startMeeting();
    }
  };

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h2>Meetings Dashboard</h2>

        <div className="start-meeting">
          <input
            type="text"
            placeholder="Enter meeting title..."
            value={newMeetingTitle}
            onChange={(e) => setNewMeetingTitle(e.target.value)}
            onKeyDown={handleKeyDown}
          />

          <button
            className="btn btn-primary"
            onClick={startMeeting}
            disabled={loading}
          >
            <FiPlay style={{ marginRight: '0.5rem' }} />
            {loading ? 'Starting...' : 'Start Meeting'}
          </button>
        </div>
      </div>

      {meetings.length === 0 ? (
        <div className="empty-state">
          <p>
            No meetings yet. Start one to begin capturing and analyzing meetings!
          </p>
        </div>
      ) : (
        <div className="meetings-list">
          {meetings.map((meeting) => (
            <div
              key={meeting.id}
              className="meeting-card"
              onClick={() => navigate(`/meeting/${meeting.id}`)}
            >
              <div className={`status ${meeting.status}`}>
                {meeting.status === 'active' ? (
                  <>
                    <FiPlay style={{ marginRight: '0.25rem' }} />
                    Active
                  </>
                ) : (
                  <>
                    <FiCheckCircle style={{ marginRight: '0.25rem' }} />
                    Completed
                  </>
                )}
              </div>

              <h3>{meeting.title}</h3>

              <p style={{ color: '#999', fontSize: '0.9rem' }}>
                {formatDistanceToNow(new Date(meeting.created_at), {
                  addSuffix: true,
                })}
              </p>

              {meeting.duration_seconds > 0 && (
                <p>
                  <FiClock style={{ marginRight: '0.5rem' }} />
                  {Math.floor(meeting.duration_seconds / 60)}m{' '}
                  {meeting.duration_seconds % 60}s
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default Dashboard;