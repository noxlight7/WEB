import { Link } from 'react-router-dom';
import { EmptyState, Icon } from './UI';
import './EditorChapters.css';

export default function EditorChapters({ bookId, chapters, busy, onDelete }) {
  return (
    <section className="editor-chapters">
      <div className="section-heading">
        <h2>
          Главы <span className="count-label">{chapters.length}</span>
        </h2>
        <Link className="text-link" to={`/studio/books/${bookId}/chapters/new`}>
          <Icon name="plus" size={17} />
          Добавить главу
        </Link>
      </div>
      {chapters.length ? (
        <ol className="chapter-list editable">
          {chapters.map((chapter) => (
            <li key={chapter.id}>
              <Link to={`/studio/books/${bookId}/chapters/${chapter.id}`}>
                <span className="chapter-number">
                  {String(chapter.number).padStart(2, '0')}
                </span>
                <span className="chapter-title">{chapter.title}</span>
                <Icon name="pen" size={17} />
              </Link>
              <button
                className="icon-button danger-text"
                title={`Удалить главу ${chapter.number}`}
                aria-label={`Удалить главу ${chapter.number}`}
                disabled={busy}
                onClick={() => onDelete(chapter)}
              >
                <Icon name="trash" size={18} />
              </button>
            </li>
          ))}
        </ol>
      ) : (
        <EmptyState
          title="Самое время для первой главы"
          action={
            <Link
              className="button secondary"
              to={`/studio/books/${bookId}/chapters/new`}
            >
              Добавить главу
            </Link>
          }
        >
          Начните историю с нескольких строк.
        </EmptyState>
      )}
    </section>
  );
}
