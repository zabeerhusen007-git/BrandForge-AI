import React from 'react';
import { VStack, HStack, LayoutContent } from '@astryxdesign/core/Layout';
import { Heading, Text } from '@astryxdesign/core/Text';
import { Button } from '@astryxdesign/core/Button';
import { Icon } from '@astryxdesign/core/Icon';
import { TextInput } from '@astryxdesign/core/TextInput';
import { Slider } from '@astryxdesign/core/Slider';
import { SegmentedControl, SegmentedControlItem } from '@astryxdesign/core/SegmentedControl';
import { Collapsible } from '@astryxdesign/core/Collapsible';
import { Grid } from '@astryxdesign/core/Grid';
import { Divider } from '@astryxdesign/core/Divider';
import { ArrowRightIcon, AdjustmentsHorizontalIcon } from '@heroicons/react/24/outline';
import { ScrollReveal } from './ScrollMotion';

const STYLES = [
  'Minimalist',
  'Geometric',
  'Futuristic',
  'Luxury',
  'Playful',
  'Vintage Emblem',
];

const PALETTE_PRESETS = [
  { name: 'Cobalt Carbon', colors: ['#0071E3', '#1D1D1F', '#5AC8FA'] },
  { name: 'Forest Moss', colors: ['#10B981', '#064E3B', '#34D399'] },
  { name: 'Ochre Ink', colors: ['#D97706', '#1C1917', '#FBBF24'] },
  { name: 'Terracotta', colors: ['#C87046', '#1A1917', '#E58E9B'] },
  { name: 'Crimson Noir', colors: ['#F43F5E', '#18181B', '#FB923C'] },
];

const SYMBOL_SUGGESTIONS = ['rocket', 'leaf', 'shield', 'crown', 'diamond', 'compass'];

export default function BriefStep({
  brief,
  setBrief,
  onGenerate,
  isGenerating,
  activeProvider,
  providerInfo,
  onQuickSwitchProvider,
  onOpenSettings,
}) {
  const updateField = (key, value) => {
    setBrief((prev) => ({ ...prev, [key]: value }));
  };

  const updateColor = (idx, value) => {
    setBrief((prev) => {
      const next = [...prev.color_palette];
      next[idx] = value;
      return { ...prev, color_palette: next };
    });
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!brief.brand_name.trim() || !brief.business_type.trim()) return;
    onGenerate();
  };

  const providers = providerInfo?.providers || {};

  return (
    <section id="brief-studio" style={{ position: 'relative', zIndex: 2 }}>
      <LayoutContent padding={6}>
        <ScrollReveal direction="up">
          <div className="studio-column">
            <div className="brief-split-grid">
              {/* Left Sticky Specification Context Rail */}
              <div className="brief-sticky-rail">
                <VStack gap={4}>
                  <VStack gap={1.5}>
                    <span className="mono-label">01 // Specification</span>
                    <Heading level={2}>
                      <span
                        className="editorial-display"
                        style={{ fontSize: 'clamp(28px, 3vw, 38px)', lineHeight: 1.06 }}
                      >
                        Identity Parameters
                      </span>
                    </Heading>
                  </VStack>

                  <Text type="supporting" color="secondary">
                    Composition geometry, motif silhouette, and ink hierarchy derive directly from the fields on the right.
                  </Text>

                  <div
                    style={{
                      borderTop: '1px solid rgba(26, 25, 23, 0.14)',
                      borderBottom: '1px solid rgba(26, 25, 23, 0.14)',
                      padding: '14px 0',
                    }}
                  >
                    <VStack gap={2.5}>
                      <HStack gap={2} hAlign="between" vAlign="center">
                        <span className="mono-label">Active Engine</span>
                        <span
                          className="mono-label"
                          style={{ color: '#c87046', fontWeight: 700 }}
                        >
                          {activeProvider}
                        </span>
                      </HStack>

                      <HStack gap={2} hAlign="between" vAlign="center">
                        <span className="mono-label">Direction</span>
                        <span className="mono-label" style={{ color: '#1A1917' }}>
                          {brief.visual_style}
                        </span>
                      </HStack>

                      <HStack gap={2} hAlign="between" vAlign="center">
                        <span className="mono-label">Ink Swatches</span>
                        <HStack gap={1.5}>
                          {brief.color_palette.map((c, idx) => (
                            <span
                              key={idx}
                              title={c}
                              style={{
                                width: 16,
                                height: 16,
                                borderRadius: 2,
                                background: c,
                                border: '1px solid rgba(26,25,23,0.18)',
                              }}
                            />
                          ))}
                        </HStack>
                      </HStack>
                    </VStack>
                  </div>

                  <Button
                    label="Model Keys & Config"
                    variant="ghost"
                    size="sm"
                    onClick={onOpenSettings}
                    icon={<Icon icon={AdjustmentsHorizontalIcon} size="sm" color="inherit" />}
                  />
                </VStack>
              </div>

              {/* Right Hairline Drafting Sheet */}
              <div className="brief-sheet-box">
                <form onSubmit={handleSubmit}>
                  <VStack gap={5}>
                    <Grid columns={{ minWidth: 220, repeat: 'fit' }} gap={4}>
                      <TextInput
                        label="Brand Name"
                        placeholder="e.g., KLE Nova"
                        value={brief.brand_name}
                        onChange={(val) => updateField('brand_name', val)}
                        isRequired
                      />
                      <TextInput
                        label="Industry Sector"
                        placeholder="e.g., AI Software, Specialty Coffee"
                        value={brief.business_type}
                        onChange={(val) => updateField('business_type', val)}
                        isRequired
                      />
                    </Grid>

                    <Divider />

                    <VStack gap={2}>
                      <span className="mono-label">Visual Grammar</span>
                      <HStack gap={2} wrap="wrap">
                        {STYLES.map((style) => (
                          <Button
                            key={style}
                            label={style}
                            size="sm"
                            variant={brief.visual_style === style ? 'primary' : 'secondary'}
                            onClick={() => updateField('visual_style', style)}
                          />
                        ))}
                      </HStack>
                    </VStack>

                    <VStack gap={2}>
                      <TextInput
                        label="Symbol / Motif"
                        placeholder="Type a motif (e.g., rocket, leaf, crest, wing)"
                        value={brief.optional_symbols}
                        onChange={(val) => updateField('optional_symbols', val)}
                        hasClear
                      />
                      <HStack gap={1.5} wrap="wrap">
                        {SYMBOL_SUGGESTIONS.map((sym) => {
                          const active = brief.optional_symbols.toLowerCase().includes(sym);
                          return (
                            <Button
                              key={sym}
                              label={sym}
                              size="sm"
                              variant={active ? 'primary' : 'ghost'}
                              onClick={() => updateField('optional_symbols', sym)}
                            />
                          );
                        })}
                      </HStack>
                    </VStack>

                    <Divider />

                    <VStack gap={2.5}>
                      <HStack gap={2} vAlign="center" hAlign="between" wrap="wrap">
                        <span className="mono-label">Color Specification</span>
                        <HStack gap={1.5} wrap="wrap">
                          {PALETTE_PRESETS.map((p) => (
                            <button
                              key={p.name}
                              type="button"
                              title={p.name}
                              onClick={() => updateField('color_palette', p.colors)}
                              style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: 3,
                                padding: '4px 8px',
                                borderRadius: 4,
                                border: '1px solid rgba(26, 25, 23, 0.14)',
                                background: 'var(--color-background-surface, #fff)',
                                cursor: 'pointer',
                              }}
                            >
                              {p.colors.map((c, i) => (
                                <span
                                  key={i}
                                  style={{
                                    width: 10,
                                    height: 10,
                                    borderRadius: 2,
                                    background: c,
                                  }}
                                />
                              ))}
                            </button>
                          ))}
                        </HStack>
                      </HStack>

                      <Grid columns={{ minWidth: 150, repeat: 'fit' }} gap={3}>
                        {['Primary', 'Secondary', 'Accent'].map((lbl, idx) => (
                          <label
                            key={lbl}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: 10,
                              padding: '8px 10px',
                              borderRadius: 4,
                              border: '1px solid rgba(26, 25, 23, 0.12)',
                              background: 'transparent',
                              cursor: 'pointer',
                              fontFamily: "'JetBrains Mono', monospace",
                              fontSize: 11.5,
                              fontWeight: 500,
                            }}
                          >
                            <input
                              type="color"
                              className="color-swatch-input"
                              value={brief.color_palette[idx] || '#C87046'}
                              onChange={(e) => updateColor(idx, e.target.value.toUpperCase())}
                            />
                            <span>
                              {lbl}: {brief.color_palette[idx]}
                            </span>
                          </label>
                        ))}
                      </Grid>
                    </VStack>

                    <VStack gap={2}>
                      <span className="mono-label">Synthesis Model</span>
                      <SegmentedControl
                        label="Generation Model"
                        value={activeProvider}
                        onChange={onQuickSwitchProvider}
                        layout="fill"
                      >
                        <SegmentedControlItem value="local_vector" label="Vector Architect" />
                        <SegmentedControlItem value="local_generative" label="Generative Mesh" />
                        <SegmentedControlItem value="local_abstract" label="Poly Abstract" />
                        {providers.huggingface?.configured && (
                          <SegmentedControlItem value="huggingface" label="FLUX.1 Cloud" />
                        )}
                        {providers.gemini?.configured && (
                          <SegmentedControlItem value="gemini" label="Gemini Cloud" />
                        )}
                        {providers.openai?.configured && (
                          <SegmentedControlItem value="openai" label="DALL·E 3" />
                        )}
                      </SegmentedControl>
                    </VStack>

                    <Collapsible
                      trigger={
                        <span className="mono-label">
                          + Optional Metadata (Tagline, Audience, Count)
                        </span>
                      }
                      defaultIsOpen={false}
                    >
                      <VStack gap={4}>
                        <Grid columns={{ minWidth: 220, repeat: 'fit' }} gap={4}>
                          <TextInput
                            label="Tagline"
                            placeholder="Optional subtitle"
                            value={brief.tagline}
                            onChange={(val) => updateField('tagline', val)}
                            isOptional
                          />
                          <TextInput
                            label="Target Audience"
                            placeholder="e.g., Architects, Engineers"
                            value={brief.target_audience}
                            onChange={(val) => updateField('target_audience', val)}
                            isOptional
                          />
                        </Grid>
                        <Slider
                          label="Output Directions"
                          value={brief.num_concepts}
                          onChange={(val) => updateField('num_concepts', Number(val))}
                          min={2}
                          max={6}
                          step={1}
                          valueDisplay="text"
                          formatValue={(v) => `${v} marks`}
                        />
                      </VStack>
                    </Collapsible>

                    <Button
                      type="submit"
                      label={isGenerating ? 'Synthesizing...' : 'Synthesize Directions'}
                      variant="primary"
                      size="lg"
                      width="100%"
                      isLoading={isGenerating}
                      endContent={<Icon icon={ArrowRightIcon} size="sm" color="inherit" />}
                    />
                  </VStack>
                </form>
              </div>
            </div>
          </div>
        </ScrollReveal>
      </LayoutContent>
    </section>
  );
}
