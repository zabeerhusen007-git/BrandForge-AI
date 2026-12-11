import React, { useEffect, useRef, useState } from 'react';

const WORDMARK_LETTERS = 'BRANDFORGE'.split('');

export default function StretchingFooter({
  hasProject,
  hasStudio,
  activeProvider,
  onSwitchProvider,
  onOpenSettings,
  onOpenProjects,
  onScrollTo,
}) {
  const [hoveredIdx, setHoveredIdx] = useState(-1);
  const [inView, setInView] = useState(false);
  const wordmarkRef = useRef(null);
  const rafRef = useRef(0);

  useEffect(() => {
    const el = wordmarkRef.current;
    if (!el || typeof IntersectionObserver === 'undefined') {
      setInView(true);
      return undefined;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setInView(true);
          }
        });
      },
      { threshold: 0.15 }
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  useEffect(() => () => {
    if (rafRef.current) window.cancelAnimationFrame(rafRef.current);
  }, []);

  const handleWordmarkPointerMove = (e) => {
    const el = wordmarkRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const ratio = (e.clientX - rect.left) / Math.max(1, rect.width);
    const nextIdx = Math.max(
      0,
      Math.min(WORDMARK_LETTERS.length - 1, Math.floor(ratio * WORDMARK_LETTERS.length))
    );
    if (rafRef.current) window.cancelAnimationFrame(rafRef.current);
    rafRef.current = window.requestAnimationFrame(() => {
      setHoveredIdx(nextIdx);
    });
  };

  const handleWordmarkPointerLeave = () => {
    if (rafRef.current) window.cancelAnimationFrame(rafRef.current);
    setHoveredIdx(-1);
  };

  const scrollTop = () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <footer className="stretching-footer" aria-label="Site Footer">
      {/* Compact Asymmetric 3-Column Top Section */}
      <div className="stretching-footer-top">
        <div className="studio-column">
          <div className="stretching-footer-grid">
            {/* Column 1: Navigation */}
            <div className="stretching-footer-col">
              <span className="stretching-footer-label">Navigation</span>
              <div className="stretching-footer-links">
                <button type="button" onClick={() => onScrollTo?.('hero')}>
                  Overview
                </button>
                <button type="button" onClick={() => onScrollTo?.('brief-studio')}>
                  Brief Studio
                </button>
                <button type="button" onClick={() => onScrollTo?.('architecture')}>
                  Architecture
                </button>
                {hasProject && (
                  <button type="button" onClick={() => onScrollTo?.('concept-gallery')}>
                    Concepts
                  </button>
                )}
                {hasStudio && (
                  <button type="button" onClick={() => onScrollTo?.('studio-inspector')}>
                    Live Studio
                  </button>
                )}
              </div>
            </div>

            {/* Column 2: Active Synthesis Engines */}
            <div className="stretching-footer-col">
              <span className="stretching-footer-label">Synthesis Engines</span>
              <div className="stretching-footer-links">
                {[
                  { id: 'local_vector', label: 'Vector Architect' },
                  { id: 'local_generative', label: 'Generative Mesh' },
                  { id: 'local_abstract', label: 'Poly Abstract' },
                ].map((eng) => (
                  <button
                    key={eng.id}
                    type="button"
                    data-active={activeProvider === eng.id ? 'true' : 'false'}
                    onClick={() => {
                      onSwitchProvider?.(eng.id);
                      onScrollTo?.('brief-studio');
                    }}
                  >
                    {eng.label}
                  </button>
                ))}
                <button type="button" onClick={onOpenSettings}>
                  API Keys & Models
                </button>
              </div>
            </div>

            {/* Column 3: Contact & Archive */}
            <div className="stretching-footer-col">
              <span className="stretching-footer-label">Studio & Archive</span>
              <div className="stretching-footer-links">
                <a href="mailto:hello@brandforge.studio">hello@brandforge.studio</a>
                <button type="button" onClick={onOpenProjects}>
                  Saved Brand Archive
                </button>
                <button type="button" onClick={scrollTop}>
                  Back to Top ↑
                </button>
              </div>
              <p className="stretching-footer-meta">
                BrandForge AI Logo Designing System · KLE Technological University
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Full-Width 100vw Viewport-Edge Stretching Wordmark */}
      <div
        ref={wordmarkRef}
        className={`stretch-wordmark ${inView ? 'is-revealed' : ''}`}
        onPointerMove={handleWordmarkPointerMove}
        onPointerLeave={handleWordmarkPointerLeave}
        aria-label="BRANDFORGE"
      >
        {WORDMARK_LETTERS.map((char, idx) => {
          const dist = hoveredIdx >= 0 ? Math.abs(idx - hoveredIdx) : -1;
          const activeScaleY = dist === 0 ? 1.24 : dist === 1 ? 1.11 : dist === 2 ? 1.04 : 1;
          const scaleY = inView ? activeScaleY : 0.86;
          const translateY = inView ? '0px' : '18%';
          const isAccentHover = dist === 0;

          return (
            <span
              key={`${char}-${idx}`}
              className="stretch-letter"
              data-accent={isAccentHover ? 'true' : 'false'}
              style={{
                transform: `scaleY(${scaleY}) translate3d(0, ${translateY}, 0)`,
                transitionDelay: hoveredIdx === -1 ? `${idx * 22}ms` : '0ms',
              }}
            >
              {char}
            </span>
          );
        })}
      </div>
    </footer>
  );
}
