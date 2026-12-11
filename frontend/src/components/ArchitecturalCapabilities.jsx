import React from 'react';
import { LayoutContent, HStack, VStack } from '@astryxdesign/core/Layout';
import { Heading, Text } from '@astryxdesign/core/Text';
import { ScrollReveal } from './ScrollMotion';

const CAPABILITY_ROWS = [
  {
    index: '01 / SEMANTICS',
    title: 'Prompt Architect',
    scope: 'Translates industry tone, geometry, and requested motifs into structured visual blueprints without cliché templates.',
    actionLabel: 'Open Brief →',
    actionKey: 'brief',
  },
  {
    index: '02 / SYNTHESIS',
    title: 'Multi-Engine Core',
    scope: 'Switch smoothly between Vector Architect, Generative Mesh, Poly Abstract, or your own FLUX.1, Gemini, and DALL·E keys.',
    actionLabel: 'Configure Models →',
    actionKey: 'models',
  },
  {
    index: '03 / LOCKUPS',
    title: 'Typographic Grid',
    scope: 'Test icon-only, squircle app icons, horizontal, and stacked wordmark compositions with live optical letter-spacing.',
    actionLabel: 'Inspect Studio →',
    actionKey: 'studio',
  },
  {
    index: '04 / DELIVERY',
    title: 'Production Kits',
    scope: 'Download scalable SVG marks, multi-resolution PNG exports, and complete dark/light Brand Kit ZIP archives.',
    actionLabel: 'Browse Projects →',
    actionKey: 'projects',
  },
];

export default function ArchitecturalCapabilities({
  onScrollBrief,
  onOpenSettings,
  onScrollStudio,
  onOpenProjects,
}) {
  const handleAction = (key) => {
    if (key === 'brief') onScrollBrief?.();
    else if (key === 'models') onOpenSettings?.();
    else if (key === 'studio') onScrollStudio?.();
    else if (key === 'projects') onOpenProjects?.();
  };

  return (
    <section
      id="architecture"
      className="arch-index-section"
      style={{ position: 'relative', zIndex: 2 }}
    >
      <LayoutContent padding={6}>
        <div className="studio-column">
          <ScrollReveal direction="up">
            <VStack gap={5}>
              <HStack gap={3} vAlign="end" hAlign="between" wrap="wrap">
                <VStack gap={1}>
                  <span className="mono-label">04 // Architecture</span>
                  <Heading level={2}>
                    <span
                      className="editorial-display"
                      style={{ fontSize: 'clamp(28px, 3vw, 38px)' }}
                    >
                      Engineered for Bespoke Identity
                    </span>
                  </Heading>
                </VStack>
                <span className="mono-label">4 Precision Layers</span>
              </HStack>

              <div className="arch-index-table" role="list">
                {CAPABILITY_ROWS.map((row, idx) => (
                  <button
                    key={row.index}
                    type="button"
                    role="listitem"
                    className="arch-index-row"
                    onClick={() => handleAction(row.actionKey)}
                    style={{ animationDelay: `${idx * 70}ms` }}
                  >
                    <span className="arch-col-index">{row.index}</span>
                    <span className="arch-col-title editorial-display">{row.title}</span>
                    <span className="arch-col-scope">
                      <span className="arch-scope-copy">{row.scope}</span>
                      <span className="arch-explore-link">{row.actionLabel}</span>
                    </span>
                  </button>
                ))}
              </div>
            </VStack>
          </ScrollReveal>
        </div>
      </LayoutContent>
    </section>
  );
}
