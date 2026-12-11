import React, { useEffect, useRef, useState } from 'react';
import { VStack, HStack, LayoutContent } from '@astryxdesign/core/Layout';
import { Heading } from '@astryxdesign/core/Text';
import { Button } from '@astryxdesign/core/Button';
import { SegmentedControl, SegmentedControlItem } from '@astryxdesign/core/SegmentedControl';
import { Lightbox } from '@astryxdesign/core/Lightbox';
import { Icon } from '@astryxdesign/core/Icon';
import {
  EyeIcon,
  ArrowUpRightIcon,
  CheckIcon,
} from '@heroicons/react/24/outline';

function ConceptTiltCard({
  concept,
  idx,
  isOddLead,
  isSelected,
  isHoveredCard,
  galleryBg,
  flipKey,
  onSelect,
  onZoom,
  onHoverChange,
}) {
  const cardRef = useRef(null);
  const rafRef = useRef(0);
  const imgUrl =
    concept.icon_url ||
    (galleryBg === 'light' ? concept.light_preview_url : concept.dark_preview_url);

  useEffect(() => () => {
    if (rafRef.current) window.cancelAnimationFrame(rafRef.current);
  }, []);

  const handlePointerMove = (e) => {
    const el = cardRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const nx = (e.clientX - rect.left) / Math.max(1, rect.width);
    const ny = (e.clientY - rect.top) / Math.max(1, rect.height);

    const rx = ((0.5 - ny) * 9).toFixed(2);
    const ry = ((nx - 0.5) * 11).toFixed(2);
    const px = ((nx - 0.5) * 13).toFixed(1);
    const py = ((ny - 0.5) * 13).toFixed(1);

    if (rafRef.current) window.cancelAnimationFrame(rafRef.current);
    rafRef.current = window.requestAnimationFrame(() => {
      el.style.transform = `perspective(1000px) rotateX(${rx}deg) rotateY(${ry}deg) translate3d(0, -5px, 0)`;
      el.style.setProperty('--mx', `${(nx * 100).toFixed(1)}%`);
      el.style.setProperty('--my', `${(ny * 100).toFixed(1)}%`);
      el.style.setProperty('--px', `${px}px`);
      el.style.setProperty('--py', `${py}px`);
    });
  };

  const handlePointerEnter = () => {
    onHoverChange(concept.id);
  };

  const handlePointerLeave = () => {
    onHoverChange(null);
    const el = cardRef.current;
    if (!el) return;
    if (rafRef.current) window.cancelAnimationFrame(rafRef.current);
    el.style.transform = 'perspective(1000px) rotateX(0deg) rotateY(0deg) translate3d(0, 0, 0)';
    el.style.setProperty('--px', '0px');
    el.style.setProperty('--py', '0px');
  };

  const stageBg =
    galleryBg === 'light'
      ? `radial-gradient(circle at 50% 42%, ${concept.primary_color}18 0%, #f8f6f1 68%, #efebe2 100%)`
      : `radial-gradient(circle at 50% 45%, rgba(255, 255, 255, 0.14) 0%, #1c1d24 44%, #0f1014 100%)`;

  return (
    <div
      className="concept-entrance"
      data-odd-lead={isOddLead ? 'true' : 'false'}
      data-hovered={isHoveredCard ? 'true' : 'false'}
      style={{ animationDelay: `${idx * 85}ms` }}
    >
      <div
        ref={cardRef}
        className="concept-card-wrap"
        data-selected={isSelected ? 'true' : 'false'}
        onPointerEnter={handlePointerEnter}
        onMouseEnter={handlePointerEnter}
        onPointerMove={handlePointerMove}
        onPointerLeave={handlePointerLeave}
        onMouseLeave={handlePointerLeave}
      >
        <div className="concept-glare" aria-hidden="true" />
        <div className="concept-card-inner">
          {/* Contact Sheet Specimen Stage */}
          <div
            key={`${concept.id}-${flipKey}`}
            className="concept-stage"
            data-flip={flipKey > 0 ? 'true' : 'false'}
            onClick={() => onSelect(concept.id)}
            style={{ background: stageBg }}
          >
            {/* Subtle Architectural Compass Reticle */}
            <svg
              className="concept-reticle"
              viewBox="0 0 200 200"
              fill="none"
              aria-hidden="true"
            >
              <circle
                cx="100"
                cy="100"
                r="86"
                stroke={galleryBg === 'light' ? '#c87046' : '#ffffff'}
                strokeOpacity="0.22"
                strokeWidth="0.9"
                strokeDasharray="4 6"
              />
              <circle
                cx="100"
                cy="100"
                r="62"
                stroke={concept.primary_color || '#c87046'}
                strokeOpacity="0.24"
                strokeWidth="0.8"
              />
              <line
                x1="100"
                y1="6"
                x2="100"
                y2="24"
                stroke={galleryBg === 'light' ? '#1a1917' : '#ffffff'}
                strokeOpacity="0.22"
                strokeWidth="1"
              />
              <line
                x1="100"
                y1="176"
                x2="100"
                y2="194"
                stroke={galleryBg === 'light' ? '#1a1917' : '#ffffff'}
                strokeOpacity="0.22"
                strokeWidth="1"
              />
            </svg>

            <img
              src={imgUrl}
              alt={concept.title}
              className={`concept-art-img ${galleryBg === 'dark' ? 'is-dark-stage' : ''}`}
            />

            {/* Monospace Specimen Header Strip inside Stage */}
            <div
              style={{
                position: 'absolute',
                top: 12,
                left: 14,
                right: 14,
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                zIndex: 4,
              }}
            >
              <span
                className="mono-label"
                style={{
                  fontSize: 10,
                  color: galleryBg === 'light' ? '#4f4942' : '#d6d2cc',
                }}
              >
                0{idx + 1} // V{concept.version} · {concept.archetype}
              </span>

              {isSelected && (
                <span
                  style={{
                    fontFamily: "'JetBrains Mono', monospace",
                    fontSize: 10,
                    fontWeight: 600,
                    letterSpacing: '0.1em',
                    textTransform: 'uppercase',
                    padding: '3px 8px',
                    borderRadius: 2,
                    background: '#c87046',
                    color: '#ffffff',
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: 4,
                  }}
                >
                  <CheckIcon width={11} height={11} strokeWidth={2.5} />
                  Selected
                </span>
              )}
            </div>

            {/* Inspect Modal Button */}
            <button
              type="button"
              aria-label={`Inspect ${concept.direction_type}`}
              onClick={(e) => {
                e.stopPropagation();
                onZoom();
              }}
              style={{
                position: 'absolute',
                bottom: 12,
                right: 12,
                zIndex: 4,
                width: 30,
                height: 30,
                borderRadius: 4,
                border:
                  galleryBg === 'light'
                    ? '1px solid rgba(26, 25, 23, 0.14)'
                    : '1px solid rgba(255, 255, 255, 0.18)',
                background:
                  galleryBg === 'light'
                    ? 'rgba(252, 251, 248, 0.9)'
                    : 'rgba(18, 18, 22, 0.85)',
                color: galleryBg === 'light' ? '#1a1917' : '#ffffff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer',
              }}
            >
              <EyeIcon width={14} height={14} />
            </button>
          </div>

          {/* Crisp Typographic Specimen Footer */}
          <HStack gap={3} vAlign="center" hAlign="between">
            <VStack gap={0.5} style={{ minWidth: 0 }}>
              <Heading level={4} maxLines={1}>
                <span className="editorial-display">{concept.direction_type}</span>
              </Heading>
              <HStack gap={1.5} vAlign="center">
                <span className="mono-label" style={{ fontSize: 10 }}>
                  {concept.archetype}
                </span>
                <span style={{ color: '#C8BEB5' }}>·</span>
                <HStack gap={1} vAlign="center">
                  {[concept.primary_color, concept.secondary_color, concept.accent_color].map(
                    (col, i) => (
                      <span
                        key={i}
                        className="concept-swatch-dot"
                        title={col}
                        style={{ background: col, borderRadius: 2 }}
                      />
                    )
                  )}
                </HStack>
              </HStack>
            </VStack>

            <Button
              label={isSelected ? 'Editing' : 'Open'}
              variant={isSelected ? 'primary' : 'secondary'}
              size="sm"
              onClick={() => onSelect(concept.id)}
              endContent={
                <Icon
                  icon={isSelected ? CheckIcon : ArrowUpRightIcon}
                  size="sm"
                  color="inherit"
                />
              }
            />
          </HStack>
        </div>
      </div>
    </div>
  );
}

export default function ConceptGallery({ project, concepts, selectedId, onSelect }) {
  const [galleryBg, setGalleryBg] = useState('light');
  const [flipKey, setFlipKey] = useState(0);
  const [lightboxIdx, setLightboxIdx] = useState(-1);
  const [hoveredCardId, setHoveredCardId] = useState(null);

  if (!concepts || concepts.length === 0) return null;

  const handleBgChange = (nextBg) => {
    setGalleryBg(nextBg);
    setFlipKey((k) => k + 1);
  };

  const gridCols = concepts.length === 3 || concepts.length === 6 ? '3' : '2';

  const lightboxItems = concepts.map((c) => ({
    type: 'image',
    src: galleryBg === 'light' ? c.light_preview_url : c.dark_preview_url,
    alt: c.title,
    caption: `${c.direction_type} (${c.archetype}) — v${c.version}`,
  }));

  return (
    <section id="concept-gallery" style={{ position: 'relative', zIndex: 2 }}>
      <LayoutContent padding={6}>
        <div className="studio-column">
          <VStack gap={5}>
            <div
              style={{
                borderTop: '1px solid rgba(26, 25, 23, 0.14)',
                paddingTop: 22,
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'flex-end',
                gap: 16,
                flexWrap: 'wrap',
              }}
            >
              <VStack gap={1}>
                <span className="mono-label">
                  02 // Contact Sheet · {concepts.length} Directions
                </span>
                <Heading level={2}>
                  <span
                    className="editorial-display"
                    style={{ fontSize: 'clamp(28px, 3vw, 38px)' }}
                  >
                    {project.brand_name} Directions
                  </span>
                </Heading>
              </VStack>

              <SegmentedControl
                label="Stage Mode"
                value={galleryBg}
                onChange={handleBgChange}
              >
                <SegmentedControlItem value="light" label="Light Stage" />
                <SegmentedControlItem value="dark" label="Dark Vault" />
              </SegmentedControl>
            </div>

            <div
              className="concept-grid"
              data-cols={gridCols}
              data-hovering={hoveredCardId ? 'true' : 'false'}
            >
              {concepts.map((concept, idx) => (
                <ConceptTiltCard
                  key={concept.id}
                  concept={concept}
                  idx={idx}
                  isOddLead={concepts.length === 5 && idx === 0}
                  isSelected={concept.id === selectedId}
                  isHoveredCard={hoveredCardId === concept.id}
                  galleryBg={galleryBg}
                  flipKey={flipKey}
                  onSelect={onSelect}
                  onZoom={() => setLightboxIdx(idx)}
                  onHoverChange={setHoveredCardId}
                />
              ))}
            </div>
          </VStack>
        </div>
      </LayoutContent>

      <Lightbox
        isOpen={lightboxIdx >= 0}
        onOpenChange={(open) => {
          if (!open) setLightboxIdx(-1);
        }}
        items={lightboxItems}
        currentIndex={Math.max(0, lightboxIdx)}
        onIndexChange={setLightboxIdx}
      />
    </section>
  );
}
