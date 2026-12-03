import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { errorMessage, readersApi } from '../api';
import ConfirmDelete from './ConfirmDelete';
import { ErrorNotice, formatDate } from './UI';
import './BookFeedback.css';

export default function BookFeedback({ bookId, user }) {
  const [comments, setComments] = useState([]);
  const [like, setLike] = useState(null);
  const [draft, setDraft] = useState('');
  const [busy, setBusy] = useState(false);
  const [pendingDelete, setPendingDelete] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    Promise.all([readersApi.comments(bookId), readersApi.likeState(bookId)])
      .then(([items, state]) => {
        if (active) {
          setComments(items);
          setLike(state);
        }
      })
      .catch((err) => {
        if (active) setError(errorMessage(err));
      });
    return () => {
      active = false;
    };
  }, [bookId]);

  async function toggleLike() {
    setBusy(true);
    setError('');
    try {
      setLike(await (like.liked ? readersApi.unlike(bookId) : readersApi.like(bookId)));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function publish(event) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      const comment = await readersApi.comment(bookId, draft.trim());
      setComments((items) => [comment, ...items]);
      setDraft('');
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    setBusy(true);
    setError('');
    try {
      await readersApi.removeComment(pendingDelete);
      setComments((items) => items.filter((item) => item.id !== pendingDelete));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setPendingDelete(null);
      setBusy(false);
    }
  }

  return (
    <section className="book-feedback" aria-labelledby="feedback-heading">
      <div className="section-heading">
        <h2 id="feedback-heading">Комментарии</h2>
        {like && (user ? (
          <button className="button secondary small" aria-pressed={like.liked}
            disabled={busy} onClick={toggleLike}>
            Нравится книга · {like.count}
          </button>
        ) : <span className="muted">Нравится книга · {like.count}</span>)}
      </div>
      <ErrorNotice>{error}</ErrorNotice>
      {!like && !error && <p role="status">Загружаем комментарии…</p>}
      {like && (
        <>
          {user ? (
            <form onSubmit={publish}>
              <div className="field">
                <label htmlFor="book-comment">Ваш комментарий</label>
                <textarea id="book-comment" rows={3} maxLength={2000} required
                  value={draft} onChange={(event) => setDraft(event.target.value)} disabled={busy} />
              </div>
              <button className="button small" disabled={busy || !draft.trim()}>Опубликовать</button>
            </form>
          ) : (
            <p><Link to="/auth" state={{ from: `/books/${bookId}` }}>Войдите</Link>, чтобы поставить лайк или оставить комментарий.</p>
          )}
          {comments.length === 0 && <p className="muted">Комментариев пока нет.</p>}
          <ul className="book-comments">
            {comments.map((comment) => (
              <li key={comment.id}>
                <div className="comment-byline">
                  <strong>{comment.reader.display_name}</strong>
                  <time dateTime={comment.created_at}>{formatDate(comment.created_at)}</time>
                  {user?.id === comment.reader.id && (
                    <button className="button secondary small" disabled={busy}
                      onClick={() => setPendingDelete(comment.id)}>Удалить</button>
                  )}
                </div>
                <p>{comment.text}</p>
              </li>
            ))}
          </ul>
        </>
      )}
      {pendingDelete !== null && (
        <ConfirmDelete title="Удалить комментарий?" busy={busy}
          onCancel={() => setPendingDelete(null)} onConfirm={remove}>
          Комментарий исчезнет со страницы книги.
        </ConfirmDelete>
      )}
    </section>
  );
}
