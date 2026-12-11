import React, { useEffect, useState } from 'react';
import { VStack, HStack, LayoutContent } from '@astryxdesign/core/Layout';
import { Heading, Text } from '@astryxdesign/core/Text';
import { Card } from '@astryxdesign/core/Card';
import { Badge } from '@astryxdesign/core/Badge';
import { Button } from '@astryxdesign/core/Button';
import { Icon } from '@astryxdesign/core/Icon';
import { SegmentedControl, SegmentedControlItem } from '@astryxdesign/core/SegmentedControl';
import { TextInput } from '@astryxdesign/core/TextInput';
import { Selector } from '@astryxdesign/core/Selector';
import { Slider } from '@astryxdesign/core/Slider';
import { Divider } from '@astryxdesign/core/Divider';
import { useStreamingText } from '@astryxdesign/core/hooks';
import {
  ArrowRightIcon,
  ArrowDownTrayIcon,
  ArchiveBoxArrowDownIcon,
} from '@heroicons/react/24/outline';
import { downloadBrandKitZip, downloadExportPng } from '../api';
import { ScrollReveal, SpringHoverBox } from './ScrollMotion';

const QUICK_ADJUSTMENTS = [
  { label: 'Line-Art Outline', text: 'Make it crisp line art outline' },
  { label: 'Negative Cutout', text: 'Convert to negative space cutout in squircle' },
  { label: 'Add Orbit Ring', text: 'Add futuristic orbital ring and sparkles' },
  { label: 'Tilt 18°', text: 'Tilt 18 degrees for dynamic motion' },
  { label: 'Hexagon Crest', text: 'Place inside a geometric hexagon frame' },
  { label: 'Minimal Frameless', text: 'Simplify to minimal frameless symbol' },
  { label: 'Emerald #10B981', text: 'Change primary color to emerald green #10B981' },
  { label: 'Luxury Gold', text: 'Luxury gold #CA8A04 serif emblem style' },
];

const FONT_OPTIONS = [
  { value: 'sans', label: 'SF / Inter Sans', className: 'font-preview-sans' },
  { value: 'display', label: 'Space Grotesk', className: 'font-preview-display' },
  { value: 'bold', label: 'Montserrat Bold', className: 'font-preview-bold' },
  { value: 'serif', label: 'Playfair Serif', className: 'font-preview-serif' },
  { value: 'mono', label: 'JetBrains Mono', className: 'font-preview-mono' },
];

export default function StudioInspector({
  project,
  concept,
  onRefine,
  isRefining,
}) {
  const [variant, setVariant] = useState('horizontal');
  const [bgMode, setBgMode] = useState('light');
  const [inspectorTab, setInspectorTab] = useState('typography');
  const [brandText, setBrandText] = useState(project?.brand_name || '');
  const [taglineText, setTaglineText] = useState(project?.tagline || '');
  const [fontFamily, setFontFamily] = useState(concept?.typography_style || 'sans');
  const [fontSize, setFontSize] = useState(72);
  const [letterSpacing, setLetterSpacing] = useState(2);
  const [customTextColor, setCustomTextColor] = useState('');
  const [exportSize, setExportSize] = useState('1024');
  const [refineText, setRefineText] = useState('');
  const [exportBusy, setExportBusy] = useState(false);

  const streamedPrompt = useStreamingText(
    concept?.image_prompt || '',
    Boolean(concept?.image_prompt),
    { speed: 'fast' }
  );

  useEffect(() => {
    if (project) {
      setBrandText(project.brand_name);
      setTaglineText(project.tagline || '');
    }
  }, [project?.id]);

  useEffect(() => {
    if (concept?.typography_style) {
      setFontFamily(concept.typography_style);
    }
  }, [concept?.id]);

  if (!concept || !project) return null;

  const fontClass =
    FONT_OPTIONS.find((f) => f.value === fontFamily)?.className || 'font-preview-sans';

  const getStageStyle = () => {
    if (bgMode === 'dark') {
      return {
        background: `radial-gradient(circle at 50% 30%, ${concept.primary_color}2e, #121216 78%)`,
        color: customTextColor || '#f5f5f7',
      };
    }
    if (bgMode === 'brand') {
      return {
        background: `linear-gradient(135deg, ${concept.primary_color}, ${concept.secondary_color})`,
        color: customTextColor || '#ffffff',
      };
    }
    if (bgMode === 'transparent') {
      return { background: 'transparent', color: customTextColor || '#1d1d1f' };
    }
    return {
      background: `radial-gradient(circle at 50% 25%, ${concept.primary_color}12, #ffffff 74%)`,
      color: customTextColor || '#1d1d1f',
    };
  };

  const stageStyle = getStageStyle();
  const exportVariantForBackend = variant === 'squircle_app' ? 'icon_only' : variant;
  const resolvedSize = Number(exportSize) || 1024;

  const handleRefineSubmit = (e) => {
    e.preventDefault();
    if (!refineText.trim() || isRefining) return;
    onRefine(concept.id, refineText.trim());
    setRefineText('');
  };

  const handleDownloadCurrent = async () => {
    setExportBusy(true);
    try {
      await downloadExportPng(concept.id, {
        variant: exportVariantForBackend,
        background: bgMode === 'brand' ? 'brand' : bgMode,
        brand_name: brandText.trim() || project.brand_name,
        tagline: taglineText,
        font_family: fontFamily,
        font_size: fontSize,
        letter_spacing: letterSpacing,
        text_color: customTextColor || null,
        size: resolvedSize,
      });
    } finally {
      setExportBusy(false);
    }
  };

  const handleDownloadIconOnly = async () => {
    setExportBusy(true);
    try {
      await downloadExportPng(concept.id, {
        variant: 'icon_only',
        background: 'transparent',
        brand_name: brandText.trim() || project.brand_name,
        tagline: '',
        font_family: fontFamily,
        font_size: fontSize,
        letter_spacing: letterSpacing,
        text_color: null,
        size: resolvedSize,
      });
    } finally {
      setExportBusy(false);
    }
  };

  const handleDownloadBrandKit = async () => {
    setExportBusy(true);
    try {
      await downloadBrandKitZip(
        concept.id,
        brandText.trim() || project.brand_name,
        taglineText
      );
    } finally {
      setExportBusy(false);
    }
  };

  return (
    <section id="studio-inspector" style={{ position: 'relative', zIndex: 2 }}>
      <LayoutContent padding={6}>
        <ScrollReveal direction="up">
          <div className="studio-column">
            <VStack gap={5}>
              {/* Header & Stage Controls */}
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
                    03 // Drafting Studio · V{concept.version} · {concept.archetype}
                  </span>
                  <Heading level={2}>
                    <span
                      className="editorial-display"
                      style={{ fontSize: 'clamp(28px, 3vw, 38px)' }}
                    >
                      {concept.title}
                    </span>
                  </Heading>
                </VStack>

                <HStack gap={2} wrap="wrap">
                  <SegmentedControl label="Lockup Variant" value={variant} onChange={setVariant}>
                    <SegmentedControlItem value="icon_only" label="Icon" />
                    <SegmentedControlItem value="squircle_app" label="Squircle" />
                    <SegmentedControlItem value="horizontal" label="Horizontal" />
                    <SegmentedControlItem value="stacked" label="Stacked" />
                  </SegmentedControl>

                  <SegmentedControl label="Canvas Background" value={bgMode} onChange={setBgMode}>
                    <SegmentedControlItem value="light" label="Paper" />
                    <SegmentedControlItem value="dark" label="Obsidian" />
                    <SegmentedControlItem value="brand" label="Brand" />
                    <SegmentedControlItem value="transparent" label="Alpha" />
                  </SegmentedControl>
                </HStack>
              </div>

            {/* Split Workspace */}
            <div className="studio-split-grid">
              <VStack gap={4}>
                {/* Precision Drafting Stage */}
                <div className="drafting-surface" style={{ overflow: 'hidden' }}>
                  <div
                    className={bgMode === 'transparent' ? 'bg-checkerboard' : ''}
                    style={{
                      minHeight: 420,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      padding: 40,
                      background: bgMode === 'transparent' ? undefined : stageStyle.background,
                      color: stageStyle.color,
                      transition: 'background 0.3s ease',
                      overflow: 'hidden',
                    }}
                  >
                        {variant === 'icon_only' && (
                          <SpringHoverBox>
                            <img
                              src={concept.icon_url}
                              alt={concept.title}
                              style={{ width: 224, height: 224, objectFit: 'contain' }}
                            />
                          </SpringHoverBox>
                        )}

                        {variant === 'squircle_app' && (
                          <SpringHoverBox>
                            <div
                              className="squircle-icon"
                              style={{
                                width: 215,
                                height: 215,
                                background: bgMode === 'dark' ? '#2c2c2e' : '#ffffff',
                                boxShadow: '0 24px 48px rgba(0,0,0,0.16), 0 4px 12px rgba(0,0,0,0.06)',
                                border: '1px solid rgba(0,0,0,0.06)',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                padding: 28,
                              }}
                            >
                              <img
                                src={concept.icon_url}
                                alt={concept.title}
                                style={{ width: '100%', height: '100%', objectFit: 'contain' }}
                              />
                            </div>
                          </SpringHoverBox>
                        )}

                        {variant === 'horizontal' && (
                          <div style={{ display: 'flex', alignItems: 'center', gap: 26, maxWidth: '100%' }}>
                            <img
                              src={concept.icon_url}
                              alt={concept.title}
                              style={{ width: 126, height: 126, objectFit: 'contain', flexShrink: 0 }}
                            />
                            <div style={{ minWidth: 0 }}>
                              <div
                                className={fontClass}
                                style={{
                                  fontSize: Math.max(24, Math.min(54, Math.round(fontSize * 0.56))),
                                  letterSpacing: `${letterSpacing}px`,
                                  lineHeight: 1.08,
                                  fontWeight: 700,
                                  wordBreak: 'break-word',
                                }}
                              >
                                {brandText || project.brand_name}
                              </div>
                              {taglineText.trim() && (
                                <div style={{ fontSize: 13.5, opacity: 0.74, marginTop: 6, letterSpacing: '0.05em' }}>
                                  {taglineText}
                                </div>
                              )}
                            </div>
                          </div>
                        )}

                        {variant === 'stacked' && (
                          <div
                            style={{
                              display: 'flex',
                              flexDirection: 'column',
                              alignItems: 'center',
                              textAlign: 'center',
                              gap: 16,
                            }}
                          >
                            <img
                              src={concept.icon_url}
                              alt={concept.title}
                              style={{ width: 152, height: 152, objectFit: 'contain' }}
                            />
                            <div>
                              <div
                                className={fontClass}
                                style={{
                                  fontSize: Math.max(22, Math.min(48, Math.round(fontSize * 0.52))),
                                  letterSpacing: `${letterSpacing}px`,
                                  lineHeight: 1.1,
                                  fontWeight: 700,
                                }}
                              >
                                {brandText || project.brand_name}
                              </div>
                              {taglineText.trim() && (
                                <div style={{ fontSize: 13, opacity: 0.74, marginTop: 5, letterSpacing: '0.05em' }}>
                                  {taglineText}
                                </div>
                              )}
                            </div>
                          </div>
                        )}
                  </div>
                </div>

                {/* Natural-Language Revision Bar */}
                <div className="drafting-surface" style={{ padding: 20 }}>
                  <form onSubmit={handleRefineSubmit}>
                    <VStack gap={3}>
                      <HStack gap={2} vAlign="center" hAlign="between" wrap="wrap">
                        <span className="mono-label">
                          Revision Pass // V{concept.version} → V{concept.version + 1}
                        </span>
                        <Text type="supporting" color="secondary">
                          Line-art, cutouts, tilts, rings, motifs, or hex overrides
                        </Text>
                      </HStack>

                      <HStack gap={2} vAlign="end">
                        <div style={{ flex: 1 }}>
                          <TextInput
                            label="Refinement instruction"
                            isLabelHidden
                            placeholder='e.g., "Make it line art outline inside a hexagon in #10B981"'
                            value={refineText}
                            onChange={setRefineText}
                            isDisabled={isRefining}
                          />
                        </div>
                        <Button
                          type="submit"
                          label={isRefining ? 'Refining...' : 'Apply'}
                          variant="primary"
                          isLoading={isRefining}
                          isDisabled={!refineText.trim()}
                          endContent={<Icon icon={ArrowRightIcon} size="sm" color="inherit" />}
                        />
                      </HStack>

                      <HStack gap={1.5} wrap="wrap">
                        {QUICK_ADJUSTMENTS.map((adj) => (
                          <Button
                            key={adj.label}
                            label={adj.label}
                            size="sm"
                            variant="secondary"
                            isDisabled={isRefining}
                            onClick={() => onRefine(concept.id, adj.text)}
                          />
                        ))}
                      </HStack>
                    </VStack>
                  </form>
                </div>
              </VStack>

              {/* Right Tabbed Inspector */}
              <Card padding={5} elevation="low">
                <VStack gap={4}>
                  <SegmentedControl
                    label="Inspector Section"
                    value={inspectorTab}
                    onChange={setInspectorTab}
                    layout="fill"
                  >
                    <SegmentedControlItem value="typography" label="Typography" />
                    <SegmentedControlItem value="export" label="Export" />
                    <SegmentedControlItem value="details" label="AI Info" />
                  </SegmentedControl>

                  {inspectorTab === 'typography' && (
                    <VStack gap={4}>
                      <TextInput
                        label="Editable Brand Name"
                        value={brandText}
                        onChange={setBrandText}
                      />
                      <TextInput
                        label="Editable Tagline"
                        placeholder="Optional subtitle"
                        value={taglineText}
                        onChange={setTaglineText}
                        isOptional
                      />
                      <Selector
                        label="Typeface Style"
                        value={fontFamily}
                        onChange={(val) => setFontFamily(val || 'sans')}
                        options={FONT_OPTIONS.map((f) => ({
                          value: f.value,
                          label: f.label,
                        }))}
                      />
                      <Slider
                        label="Font Size"
                        value={fontSize}
                        onChange={(v) => setFontSize(Number(v))}
                        min={36}
                        max={120}
                        step={2}
                        valueDisplay="text"
                        formatValue={(v) => `${v}px`}
                      />
                      <Slider
                        label="Letter Spacing"
                        value={letterSpacing}
                        onChange={(v) => setLetterSpacing(Number(v))}
                        min={-2}
                        max={16}
                        step={1}
                        valueDisplay="text"
                        formatValue={(v) => `${v}px`}
                      />
                      <HStack gap={2} vAlign="center" hAlign="between">
                        <Text type="supporting" weight="semibold">
                          Text Color Override
                        </Text>
                        <HStack gap={2} vAlign="center">
                          <input
                            type="color"
                            className="color-swatch-input"
                            value={customTextColor || (bgMode === 'dark' ? '#F5F5F7' : '#1D1D1F')}
                            onChange={(e) => setCustomTextColor(e.target.value.toUpperCase())}
                          />
                          {customTextColor && (
                            <Button
                              label="Auto"
                              size="sm"
                              variant="ghost"
                              onClick={() => setCustomTextColor('')}
                            />
                          )}
                        </HStack>
                      </HStack>
                    </VStack>
                  )}

                  {inspectorTab === 'export' && (
                    <VStack gap={4}>
                      <VStack gap={2}>
                        <Text type="supporting" weight="semibold">
                          Output Resolution
                        </Text>
                        <SegmentedControl
                          label="Export Resolution"
                          value={exportSize}
                          onChange={setExportSize}
                          layout="fill"
                        >
                          <SegmentedControlItem value="512" label="512px" />
                          <SegmentedControlItem value="1024" label="1024px" />
                          <SegmentedControlItem value="2048" label="2048px" />
                        </SegmentedControl>
                      </VStack>

                      <Button
                        label="Download Lockup PNG"
                        variant="primary"
                        width="100%"
                        isLoading={exportBusy}
                        onClick={handleDownloadCurrent}
                        icon={<Icon icon={ArrowDownTrayIcon} size="sm" color="inherit" />}
                      />

                      <Button
                        label="Download Transparent Icon PNG"
                        variant="secondary"
                        width="100%"
                        isDisabled={exportBusy}
                        onClick={handleDownloadIconOnly}
                        icon={<Icon icon={ArrowDownTrayIcon} size="sm" color="inherit" />}
                      />

                      <Divider />

                      <Button
                        label="Export Complete Brand Kit (.ZIP)"
                        variant="secondary"
                        width="100%"
                        isDisabled={exportBusy}
                        onClick={handleDownloadBrandKit}
                        icon={<Icon icon={ArchiveBoxArrowDownIcon} size="sm" color="inherit" />}
                      />
                      <Text type="supporting" color="secondary" justify="center">
                        Includes light & dark lockups, stacked mark, transparent icon PNG, SVG, and brand guidelines JSON.
                      </Text>
                    </VStack>
                  )}

                  {inspectorTab === 'details' && (
                    <VStack gap={3}>
                      <VStack gap={1}>
                        <Text type="supporting" weight="semibold">
                          Color Palette
                        </Text>
                        <HStack gap={2} wrap="wrap">
                          {[concept.primary_color, concept.secondary_color, concept.accent_color].map(
                            (col, idx) => (
                              <Badge key={idx} label={col} variant="neutral" />
                            )
                          )}
                        </HStack>
                      </VStack>

                      <VStack gap={1}>
                        <Text type="supporting" weight="semibold">
                          Design Rationale
                        </Text>
                        <Text type="supporting" color="secondary">
                          {concept.rationale}
                        </Text>
                      </VStack>

                      <VStack gap={1}>
                        <Text type="supporting" weight="semibold">
                          Stage A — Language Model Prompt
                        </Text>
                        <Card padding={3} variant="muted">
                          <Text type="supporting" color="secondary">
                            {streamedPrompt || concept.image_prompt}
                          </Text>
                        </Card>
                      </VStack>

                      <VStack gap={1}>
                        <Text type="supporting" color="secondary">
                          LLM: {concept.model_info?.llm_model || 'TF-IDF Semantic Architect'}
                        </Text>
                        <Text type="supporting" color="secondary">
                          Image: {concept.model_info?.image_model || '4x SSAA Synthesizer'}
                        </Text>
                      </VStack>
                    </VStack>
                  )}
                </VStack>
              </Card>
            </div>
            </VStack>
          </div>
        </ScrollReveal>
      </LayoutContent>
    </section>
  );
}
