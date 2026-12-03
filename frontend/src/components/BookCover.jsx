import './BookCover.css';

export default function BookCover({ book, large = false }) {
  return (
    <div
      className={`book-cover cover-${(book.id - 1) % 6} ${large ? 'cover-large' : ''}`}
      aria-hidden="true"
    >
      <span className="cover-imprint">ПЕРЕПЛЁТ · АВТОРСКАЯ БИБЛИОТЕКА</span>
      <span className="cover-title">{book.title}</span>
      <span className="cover-author">{book.author.display_name}</span>
      <span className="cover-rule" />
    </div>
  );
}
