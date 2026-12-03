import { useEffect, useState } from 'react';
import { Link, Route, Routes, useLocation } from 'react-router-dom';
import { RequireAuth } from './auth';
import SiteHeader from './components/SiteHeader';
import { ErrorNotice, Icon } from './components/UI';
import Catalog from './pages/Catalog';
import BookPage from './pages/BookPage';
import Reader from './pages/Reader';
import AuthPage from './pages/AuthPage';
import Studio from './pages/Studio';
import BookEditor from './pages/BookEditor';
import ChapterEditor from './pages/ChapterEditor';

export default function App() {
  const [error, setError] = useState('');
  const location = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
    setError('');
  }, [location.pathname]);

  return (
    <>
      <SiteHeader onError={setError} />
      <main id="main" className="main-content">
        <ErrorNotice>{error}</ErrorNotice>
        <Routes>
          <Route path="/" element={<Catalog />} />
          <Route path="/books/:bookId" element={<BookPage />} />
          <Route
            path="/books/:bookId/chapters/:chapterId"
            element={<Reader />}
          />
          <Route path="/auth" element={<AuthPage />} />
          <Route
            path="/studio"
            element={
              <RequireAuth>
                <Studio />
              </RequireAuth>
            }
          />
          <Route
            path="/studio/new"
            element={
              <RequireAuth>
                <BookEditor />
              </RequireAuth>
            }
          />
          <Route
            path="/studio/books/:bookId"
            element={
              <RequireAuth>
                <BookEditor />
              </RequireAuth>
            }
          />
          <Route
            path="/studio/books/:bookId/chapters/new"
            element={
              <RequireAuth>
                <ChapterEditor />
              </RequireAuth>
            }
          />
          <Route
            path="/studio/books/:bookId/chapters/:chapterId"
            element={
              <RequireAuth>
                <ChapterEditor />
              </RequireAuth>
            }
          />
          <Route
            path="*"
            element={
              <div className="empty-state">
                <span className="eyebrow">404</span>
                <h1>Эта страница потерялась</h1>
                <p>Попробуйте начать с библиотеки.</p>
                <Link className="button" to="/">
                  К книгам <Icon name="arrow" />
                </Link>
              </div>
            }
          />
        </Routes>
      </main>
      <footer className="site-footer">
        <span className="footer-brand">переплёт.</span>
        <span>Истории, которые хочется читать.</span>
        <Link to="/studio/new">
          Написать свою <Icon name="pen" size={15} />
        </Link>
      </footer>
    </>
  );
}
