import React from 'react';
import { VStack, HStack, LayoutContent } from '@astryxdesign/core/Layout';
import { Heading, Text } from '@astryxdesign/core/Text';
import { Button } from '@astryxdesign/core/Button';
import { Icon } from '@astryxdesign/core/Icon';
import { ArrowRightIcon, PlayIcon } from '@heroicons/react/24/outline';
import { ScrollReveal } from './ScrollMotion';
import BrandLogoShowcase from './BrandLogoShowcase';

const PROCESS_LEDGER = [
  {
    code: '01 // BRIEF',
    title: 'Specification Sheet',
    desc: 'Capture industry sector, symbol motif, visual grammar, and ink palette.',
  },
  {
    code: '02 // EXPLORE',
    title: 'Contact Sheet',
    desc: 'Review four structurally distinct directions side-by-side without boilerplate templates.',
  },
  {
    code: '03 // PRODUCE',
    title: 'Drafting Studio',
    desc: 'Adjust geometry via prompt, tune wordmark kerning, and export production SVG/ZIP.',
  },
];

export default function HeroSection({ onStartBrief, onQuickDemo }) {
  return (
    <section id="hero" style={{ position: 'relative', zIndex: 2 }}>
      <LayoutContent padding={6}>
        <div className="studio-column">
          <VStack gap={6}>
            {/* Tight Metadata Header Bar (Anti-Slop Rule 2: Contrast tight strips with display type) */}
            <div className="hero-meta-strip">
              <span className="mono-label">SYS // BRANDFORGE STUDIO</span>
              <span className="mono-label">LOCAL ENGINE ACTIVE · ZERO KEY REQUIRED</span>
              <span className="mono-label">EXPORT: SVG · PNG · BRAND KIT</span>
            </div>

            {/* Asymmetric 12-Column Swiss Editorial Split Hero */}
            <ScrollReveal direction="up">
              <div className="hero-split">
                <VStack gap={3}>
                  <Heading
                    level={1}
                    type="display-1"
                    textWrap="balance"
                  >
                    <span
                      className="editorial-display"
                      style={{
                        fontSize: 'clamp(42px, 5.2vw, 66px)',
                        lineHeight: 1.02,
                        letterSpacing: '-0.045em',
                        fontWeight: 400,
                      }}
                    >
                      Precision identity marks,{' '}
                      <span className="editorial-accent">forged</span> from brief to vector.
                    </span>
                  </Heading>
                </VStack>

                <VStack gap={4}>
                  <Text type="body" color="secondary">
                    An editorial logo workbench engineered like an industrial instrument. Set your motif, geometry, and ink palette—then compare directions and export production assets.
                  </Text>

                  <HStack gap={3} wrap="wrap">
                    <Button
                      label="Open Brief Studio"
                      variant="primary"
                      size="lg"
                      onClick={onStartBrief}
                      endContent={<Icon icon={ArrowRightIcon} size="sm" color="inherit" />}
                    />
                    <Button
                      label="Run Sample Brief"
                      variant="secondary"
                      size="lg"
                      onClick={onQuickDemo}
                      icon={<Icon icon={PlayIcon} size="sm" color="inherit" />}
                    />
                  </HStack>
                </VStack>
              </div>
            </ScrollReveal>

            {/* Full-Width 3D Walnut & Brass Brand Marks Shelf */}
            <ScrollReveal direction="scale" delay={70}>
              <BrandLogoShowcase />
            </ScrollReveal>

            {/* Exposed-Hairline 3-Column Workflow Ledger (No generic cards, no rounded icon boxes) */}
            <ScrollReveal direction="up" delay={120}>
              <div className="hero-ledger">
                {PROCESS_LEDGER.map((item) => (
                  <div key={item.code} className="hero-ledger-cell">
                    <span className="mono-label" style={{ color: '#c87046' }}>
                      {item.code}
                    </span>
                    <Heading level={4}>{item.title}</Heading>
                    <Text type="supporting" color="secondary">
                      {item.desc}
                    </Text>
                  </div>
                ))}
              </div>
            </ScrollReveal>
          </VStack>
        </div>
      </LayoutContent>
    </section>
  );
}
