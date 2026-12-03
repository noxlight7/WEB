import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { errorMessage } from '../api';
import { useAuth } from '../auth';
import { Icon } from './UI';
import './SiteHeader.css';

export default function SiteHeader({ onError }) {
  const { user, loading, logout } = useAuth();
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  async function signOut() {
    setBusy(true);
    try {
      await logout();
      navigate('/');
    } catch (err) {
      onError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <a className="skip-link" href="#main">
        Перейти к содержимому
      </a>
      <header className="site-header">
        <div className="header-inner">
          <Link to="/" className="brand" aria-label="Переплёт — на главную">
            <span className="brand-mark">
              <Icon name="book" size={21} />
            </span>
            переплёт<span className="brand-period">.</span>
          </Link>
          <nav className="main-nav" aria-label="Основная навигация">
            <NavLink to="/" end>
              Библиотека
            </NavLink>
            <NavLink to="/studio">Мои книги</NavLink>
          </nav>
          <div className="account-nav">
            {loading ? (
              <span className="muted">Загрузка…</span>
            ) : user ? (
              <>
                <span className="user-name">{user.display_name}</span>
                <button
                  className="logout-button"
                  disabled={busy}
                  onClick={signOut}
                >
                  {busy ? 'Выходим…' : 'Выйти'}
                </button>
              </>
            ) : (
              <Link className="button small secondary" to="/auth">
                Войти <Icon name="arrow" size={16} />
              </Link>
            )}
          </div>
        </div>
      </header>
    </>
  );
}
