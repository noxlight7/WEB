import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { booksApi, chaptersApi, readersApi, errorMessage } from '../api';
import { useAuth } from '../auth';
import BookCover from '../components/BookCover';
import BookFeedback from '../components/BookFeedback';
import {
  BackLink,
  chapterLabel,
  EmptyState,
  ErrorNotice,
  formatDate,
  Icon,
  Loading,
} from '../components/UI';
import './BookPage.css';

export default function BookPage() {
  const { bookId } = useParams();
  const { user, loading: sessionLoading } = useAuth();
  const [savedChapterId, setSavedChapterId] = useState(null);
  const [progressError, setProgressError] = useState('');
  const [book, setBook] = useState(null);
  const [chapters, setChapters] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    if (sessionLoading) return;
    let active = true;
    setLoading(true);
    setError('');
    setProgressError('');
    const progress = user ? readersApi.progress(bookId).catch((err) => {
      if (active) setProgressError(`Не удалось загрузить место чтения. ${errorMessage(err)}`);
      return null;
    }) : null;
    Promise.all([booksApi.get(bookId), chaptersApi.list(bookId), progress])
      .then(([bookData, chapterData, saved]) => {
        if (active) {
          setSavedChapterId(saved?.chapter_id ?? null);
          setBook(bookData);
          setChapters(chapterData);
        }
      })
      .catch((err) => {
        if (active) setError(errorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [bookId, user, sessionLoading]);

  if (loading) return <Loading />;
  if (error)
    return (
      <div className="narrow-page">
        <BackLink to="/">В библиотеку</BackLink>
        <ErrorNotice>{error}</ErrorNotice>
      </div>
    );
  const savedChapter = chapters.find((chapter) => chapter.id === savedChapterId);
  return (
    <div className="book-page">
      <BackLink to="/">В библиотеку</BackLink>
      <section className="book-layout">
        <BookCover book={book} large />
        <div className="book-intro">
          <p className="eyebrow">АВТОРСКАЯ КНИГА</p>
          <h1>{book.title}</h1>
          <p className="byline">{book.author.display_name}</p>
          <p className="intro-description">
            {book.description || 'Автор ещё не добавил описание.'}
          </p>
          <div className="book-meta">
            <span>
              <Icon name="book" size={17} />
              {chapterLabel(chapters.length)}
            </span>
            <span>На полке с {formatDate(book.created_at)}</span>
          </div>
          <div className="actions">
            {chapters.length > 0 && (
              <Link
                className="button"
                to={`/books/${bookId}/chapters/${savedChapter?.id ?? chapters[0].id}`}
              >
                {savedChapter ? `Продолжить с главы ${savedChapter.number}` : 'Начать читать'}
                <Icon name="arrow" size={18} />
              </Link>
            )}
            {user?.id === book.author.id && (
              <Link className="button secondary" to={`/studio/books/${bookId}`}>
                <Icon name="pen" size={17} />
                Редактировать
              </Link>
            )}
          </div>
          <ErrorNotice>{progressError}</ErrorNotice>
        </div>
      </section>
      <section className="contents-section">
        <div className="section-heading">
          <h2>Оглавление</h2>
          <span className="muted">{chapterLabel(chapters.length)}</span>
        </div>
        {chapters.length ? (
          <ol className="chapter-list">
            {chapters.map((chapter) => (
              <li key={chapter.id}>
                <Link to={`/books/${bookId}/chapters/${chapter.id}`}>
                  <span className="chapter-number">
                    {String(chapter.number).padStart(2, '0')}
                  </span>
                  <span className="chapter-title">{chapter.title}</span>
                  <Icon name="arrow" size={19} />
                </Link>
              </li>
            ))}
          </ol>
        ) : (
          <EmptyState
            title="История скоро начнётся"
            action={
              user?.id === book.author.id && (
                <Link
                  className="button"
                  to={`/studio/books/${bookId}/chapters/new`}
                >
                  Добавить первую главу
                </Link>
              )
            }
          >
            Автор пока не добавил ни одной главы.
          </EmptyState>
        )}
      </section>
      <BookFeedback key={`${book.id}-${user?.id ?? 'guest'}`} bookId={book.id} user={user} />
    </div>
  );
}
