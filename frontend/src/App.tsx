import React, { useState } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import './App.css';
import Dashboard from './pages/Dashboard.tsx';
import MeetingDetail from './pages/MeetingDetail.tsx';
import Navigation from './components/Navigation.tsx';

function App() {
  const [userId] = useState('user_' + Math.random().toString(36).substring(2, 11));

  return (
    <BrowserRouter>
      <div className="App">
        <Navigation userId={userId} />
        <Routes>
          <Route path="/" element={<Dashboard userId={userId} />} />
          <Route path="/meeting/:meetingId" element={<MeetingDetail userId={userId} />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

export default App;
