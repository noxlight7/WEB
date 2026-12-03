import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { booksApi, chaptersApi, errorMessage } from '../api';
import { useAuth } from '../auth';
import ConfirmDelete from '../components/ConfirmDelete';
import EditorChapters from '../components/EditorChapters';
import {
  BackLink,
  chapterLabel,
  ErrorNotice,
  Icon,
  Loading,
} from '../components/UI';
import './BookEditor.css';

export default function BookEditor() {
  const { bookId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [values, setValues] = useState({ title: '', description: '' });
  const [chapters, setChapters] = useState([]);
  const [loading, setLoading] = useState(Boolean(bookId));
  const [loadError, setLoadError] = useState('');
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [fromEpub, setFromEpub] = useState(false);
  const [pendingDelete, setPendingDelete] = useState(null);
  useEffect(() => {
    let active = true;
    setSaved(false);
    setError('');
    setLoadError('');
    setFromEpub(false);
    if (!bookId) {
      setValues({ title: '', description: '' });
      setChapters([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    Promise.all([booksApi.get(bookId), chaptersApi.list(bookId)])
      .then(([book, list]) => {
        if (!active) return;
        if (book.author.id !== user.id) {
          setLoadError('Редактировать эту книгу может только её автор.');
          return;
        }
        setValues({ title: book.title, description: book.description });
        setChapters(list);
      })
      .catch((err) => {
        if (active) setLoadError(errorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [bookId, user.id]);

  async function save(event) {
    event.preventDefault();
    const file = event.currentTarget.elements.epub?.files[0];
    if (file && file.size > 10 * 1024 ** 2) {
      setError('Максимальный размер EPUB — 10 МБ.');
      return;
    }
    setBusy(true);
    setError('');
    setSaved(false);
    try {
      if (bookId) {
        const updated = await booksApi.update(bookId, values);
        setValues({ title: updated.title, description: updated.description });
        setSaved(true);
      } else {
        const book = file ? await booksApi.importEpub(file) : await booksApi.create(values);
        navigate(`/studio/books/${book.id}`, { replace: true });
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function confirmDeletion() {
    setBusy(true);
    setError('');
    setSaved(false);
    try {
      if (pendingDelete.kind === 'book') {
        await booksApi.remove(bookId);
        navigate('/studio', { replace: true });
      } else {
        await chaptersApi.remove(pendingDelete.chapter.id);
        setChapters((current) =>
          current.filter((item) => item.id !== pendingDelete.chapter.id),
        );
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
      setPendingDelete(null);
    }
  }

  if (loading) return <Loading />;
  if (loadError)
    return (
      <div className="narrow-page">
        <BackLink to="/studio">Мои книги</BackLink>
        <ErrorNotice>{loadError}</ErrorNotice>
      </div>
    );
  return (
    <div className="editor-page">
      <BackLink to="/studio">Мои книги</BackLink>
      <section className="page-heading compact">
        <div>
          <p className="eyebrow">МАСТЕРСКАЯ АВТОРА</p>
          <h1>{bookId ? 'Ваша книга' : 'Новая история'}</h1>
        </div>
        {bookId ? (
          <Link className="button secondary" to={`/books/${bookId}`}>
            Как видят читатели
            <Icon name="arrow" size={17} />
          </Link>
        ) : (
          <button
            className="button secondary"
            disabled={busy}
            onClick={() => {
              setFromEpub(!fromEpub);
              setError('');
            }}
          >
            {fromEpub ? 'Заполнить вручную' : 'Загрузить EPUB'}
          </button>
        )}
      </section>
      <div className="editor-layout">
        <div>
          <form className="editor-form" onSubmit={save}>
            <h2>{fromEpub ? 'Книга из EPUB' : 'О книге'}</h2>
            <ErrorNotice>{error}</ErrorNotice>
            {saved && (
              <div className="notice success" role="status">
                <Icon name="check" size={18} />
                Книга сохранена.
              </div>
            )}
            {fromEpub ? (
              <div className="field">
                <label htmlFor="epub">Файл EPUB</label>
                <input
                  id="epub"
                  name="epub"
                  type="file"
                  accept=".epub,application/epub+zip"
                  aria-describedby="epub-hint"
                  required
                  disabled={busy}
                />
                <span id="epub-hint" className="field-hint">
                  До 10 МБ. Книга и текст её глав появятся в каталоге под вашим именем.
                </span>
              </div>
            ) : (
              <>
                <div className="field">
                  <label htmlFor="book-title">Название</label>
                  <input
                    id="book-title"
                    value={values.title}
                    onChange={(e) => {
                      setValues({ ...values, title: e.target.value });
                      setSaved(false);
                    }}
                    maxLength={160}
                    required
                    disabled={busy}
                    placeholder="Как называется ваша история?"
                  />
                </div>
                <div className="field">
                  <label htmlFor="book-description">Описание</label>
                  <textarea
                    id="book-description"
                    value={values.description}
                    onChange={(e) => {
                      setValues({ ...values, description: e.target.value });
                      setSaved(false);
                    }}
                    maxLength={2000}
                    rows={6}
                    disabled={busy}
                    placeholder="Несколько слов, с которых начнётся знакомство читателя с книгой."
                  />
                  <span className="field-hint">
                    {values.description.length} / 2000
                  </span>
                </div>
              </>
            )}
            <button className="button" disabled={busy}>
              {busy
                ? 'Сохраняем…'
                : bookId
                  ? 'Сохранить книгу'
                  : fromEpub ? 'Опубликовать книгу' : 'Создать книгу'}
              <Icon name="check" size={18} />
            </button>
          </form>
          {bookId && (
            <EditorChapters
              bookId={bookId}
              chapters={chapters}
              busy={busy}
              onDelete={(chapter) => setPendingDelete({ kind: 'chapter', chapter })}
            />
          )}
        </div>
        <aside className="editor-aside">
          <p className="eyebrow">НА ПОЛЯХ</p>
          <h3>
            Сначала слова.
            <br />
            <em>Потом целый мир.</em>
          </h3>
          <p>
            {bookId
              ? 'Сохранённые изменения сразу доступны читателям. Номера определяют порядок глав.'
              : 'Создайте книгу вручную или загрузите EPUB с готовыми главами. После публикации вы сможете отредактировать текст.'}
          </p>
          {bookId && (
            <>
              <div className="aside-stat">
                <strong>{chapters.length}</strong>
                <span>
                  {chapterLabel(chapters.length).split(' ').slice(1).join(' ')}{' '}
                  в книге
                </span>
              </div>
              <button
                className="text-link danger-text"
                onClick={() => setPendingDelete({ kind: 'book' })}
                disabled={busy}
              >
                <Icon name="trash" size={16} />
                Удалить книгу
              </button>
            </>
          )}
        </aside>
      </div>
      {pendingDelete && (
        <ConfirmDelete
          title={
            pendingDelete.kind === 'book' ? 'Удалить книгу?' : 'Удалить главу?'
          }
          busy={busy}
          onCancel={() => setPendingDelete(null)}
          onConfirm={confirmDeletion}
        >
          {pendingDelete.kind === 'book'
            ? `Книга «${values.title}» и все её главы будут удалены. Это действие нельзя отменить.`
            : `Глава «${pendingDelete.chapter.title}» будет удалена. Это действие нельзя отменить.`}
        </ConfirmDelete>
      )}
    </div>
  );
}
