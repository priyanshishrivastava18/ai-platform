import React from 'react';
import { Link } from 'react-router-dom';
import { FiMic, FiHome } from 'react-icons/fi';

interface NavigationProps {
  userId: string;
}

const Navigation: React.FC<NavigationProps> = ({ userId }) => {
  return (
    <nav>
      <Link to="/" style={{ textDecoration: 'none', color: 'inherit' }}>
        <h1>
          <FiMic />
          AI Meeting Platform
        </h1>
      </Link>
      <div className="nav-links">
        <Link to="/">
          <FiHome /> Dashboard
        </Link>
        <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>
          {userId.substring(0, 10)}
        </span>
      </div>
    </nav>
  );
};

export default Navigation;
