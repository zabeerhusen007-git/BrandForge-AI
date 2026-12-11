import React, { useEffect, useState } from 'react';
import { Theme } from '@astryxdesign/core/theme';
import { AppShell } from '@astryxdesign/core/AppShell';
import { TopNav, TopNavHeading, TopNavItem } from '@astryxdesign/core/TopNav';
import { Button } from '@astryxdesign/core/Button';
import { Icon } from '@astryxdesign/core/Icon';
import { Badge } from '@astryxdesign/core/Badge';
import { Banner } from '@astryxdesign/core/Banner';
import { HStack, VStack, LayoutContent } from '@astryxdesign/core/Layout';
import { Card } from '@astryxdesign/core/Card';
import { Heading, Text } from '@astryxdesign/core/Text';
import {
  SunIcon,
  MoonIcon,
  FolderIcon,
  CpuChipIcon,
} from '@heroicons/react/24/outline';
import { brandForgeTheme } from './theme';
import {
  deleteProject,
  fetchProjects,
  fetchProviders,
  generateLogos,
  refineConcept,
  updateProviders,
} from './api';
import { ScrollProgressBar } from './components/ScrollMotion';
import BlossomCanvas from './components/BlossomCanvas';
import HeroSection from './components/HeroSection';
import BriefStep from './components/BriefStep';
import ConceptGallery from './components/ConceptGallery';
import StudioInspector from './components/StudioInspector';
import ArchitecturalCapabilities from './components/ArchitecturalCapabilities';
import StretchingFooter from './components/StretchingFooter';
import ModelSettingsModal from './components/ModelSettingsModal';
import HistoryDrawer from './components/HistoryDrawer';

const INITIAL_BRIEF = {
  brand_name: 'KLE Nova',
  tagline: 'Intelligence in Motion',
  business_type: 'AI Software & Cloud',
  target_audience: 'Developers and Tech Startups',
  visual_style: 'Futuristic',
  color_palette: ['#0071E3', '#1D1D1F', '#38BDF8'],
  optional_symbols: 'rocket',
  num_concepts: 4,
};

function scrollToId(id) {
  const el = document.getElementById(id);
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
}

export default function App() {
  const [themeMode, setThemeMode] = useState('light');
  const [brief, setBrief] = useState(INITIAL_BRIEF);
  const [projects, setProjects] = useState([]);
  const [activeProject, setActiveProject] = useState(null);
  const [selectedConceptId, setSelectedConceptId] = useState(null);
  const [providerInfo, setProviderInfo] = useState(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isRefining, setIsRefining] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [noticeMsg, setNoticeMsg] = useState('');
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const loadInitial = async () => {
      for (let attempt = 0; attempt < 5; attempt++) {
        try {
          const [prov, projList] = await Promise.all([fetchProviders(), fetchProjects()]);
          if (cancelled) return;
          setErrorMsg('');
          setProviderInfo(prov);
          setProjects(projList);
          if (projList.length > 0) {
            setActiveProject(projList[0]);
            setSelectedConceptId(projList[0].concepts?.[0]?.id || null);
          }
          return;
        } catch (err) {
          if (attempt === 4 && !cancelled) {
            setErrorMsg(`Backend unavailable: ${err.message}`);
          } else {
            await new Promise((r) => setTimeout(r, 800));
          }
        }
      }
    };
    loadInitial();
    return () => {
      cancelled = true;
    };
  }, []);

  const activeProviderKey = providerInfo?.active_provider || 'local_vector';

  const handleQuickSwitchProvider = async (providerKey) => {
    setErrorMsg('');
    setNoticeMsg('');
    try {
      const updated = await updateProviders({ default_provider: providerKey });
      setProviderInfo(updated);
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const runGenerate = async (overrideBrief = null) => {
    const targetBrief = overrideBrief || brief;
    setErrorMsg('');
    setNoticeMsg('');
    setIsGenerating(true);
    try {
      const created = await generateLogos({ ...targetBrief, provider: activeProviderKey });
      setActiveProject(created);
      setSelectedConceptId(created.concepts?.[0]?.id || null);
      setProjects((prev) => [created, ...prev.filter((p) => p.id !== created.id)]);
      const firstInfo = created.concepts?.[0]?.model_info || {};
      if (firstInfo.image_fallback_reason || firstInfo.llm_fallback_reason) {
        setNoticeMsg(
          firstInfo.image_fallback_reason || firstInfo.llm_fallback_reason
        );
      }
      setTimeout(() => scrollToId('concept-gallery'), 140);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleRefine = async (conceptId, instruction) => {
    setErrorMsg('');
    setNoticeMsg('');
    setIsRefining(true);
    try {
      const refined = await refineConcept(conceptId, instruction, activeProviderKey);
      setActiveProject((prev) => {
        if (!prev) return prev;
        const updated = { ...prev, concepts: [...prev.concepts, refined] };
        setProjects((list) => list.map((p) => (p.id === updated.id ? updated : p)));
        return updated;
      });
      setSelectedConceptId(refined.id);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setIsRefining(false);
    }
  };

  const handleDeleteProject = async (projectId) => {
    try {
      await deleteProject(projectId);
      setProjects((prev) => {
        const next = prev.filter((p) => p.id !== projectId);
        if (activeProject?.id === projectId) {
          setActiveProject(next[0] || null);
          setSelectedConceptId(next[0]?.concepts?.[0]?.id || null);
        }
        return next;
      });
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleSaveProviders = async (payload) => {
    const updated = await updateProviders(payload);
    setProviderInfo(updated);
  };

  const shortEngineLabel =
    activeProviderKey === 'huggingface'
      ? 'FLUX.1'
      : activeProviderKey === 'gemini'
      ? 'Gemini'
      : activeProviderKey === 'openai'
      ? 'DALL·E 3'
      : activeProviderKey === 'local_generative'
      ? 'Mesh AI'
      : activeProviderKey === 'local_abstract'
      ? 'Poly AI'
      : 'Vector AI';

  const selectedConcept =
    activeProject?.concepts?.find((c) => c.id === selectedConceptId) ||
    activeProject?.concepts?.[0] ||
    null;

  return (
    <Theme theme={brandForgeTheme} mode={themeMode}>
      <ScrollProgressBar />

      {/* Minimal Off-White Falling Sakura Blossoms with Hover/Touch Physics */}
      <BlossomCanvas isEnabled={true} />

      <div className="brandforge-shell" style={{ position: 'relative', zIndex: 2 }}>
        <AppShell
          height="auto"
          variant="wash"
          topNav={
            <TopNav
              label="Main Navigation"
              heading={
                <TopNavHeading
                  heading="BrandForge"
                  href="#hero"
                  icon={
                    <svg
                      width="24"
                      height="24"
                      viewBox="0 0 24 24"
                      fill="none"
                      aria-hidden="true"
                    >
                      <circle cx="12" cy="12" r="9.5" stroke="currentColor" strokeWidth="1.8" />
                      <polygon points="12,5.5 16,12 12,18.5 8,12" fill="#c87046" />
                    </svg>
                  }
                />
              }
            startContent={
              <>
                <TopNavItem label="Overview" href="#hero" />
                <TopNavItem label="Brief Studio" href="#brief-studio" />
                <TopNavItem label="Architecture" href="#architecture" />
                {activeProject && <TopNavItem label="Concepts" href="#concept-gallery" />}
                {selectedConcept && <TopNavItem label="Live Studio" href="#studio-inspector" />}
              </>
            }
            endContent={
              <HStack gap={2} vAlign="center">
                <Button
                  label={themeMode === 'light' ? 'Dark' : 'Light'}
                  variant="ghost"
                  size="sm"
                  isIconOnly
                  onClick={() => setThemeMode((m) => (m === 'light' ? 'dark' : 'light'))}
                  icon={
                    <Icon
                      icon={themeMode === 'light' ? MoonIcon : SunIcon}
                      size="sm"
                      color="inherit"
                    />
                  }
                />
                <Button
                  label="Projects"
                  variant="secondary"
                  size="sm"
                  onClick={() => setHistoryOpen(true)}
                  icon={<Icon icon={FolderIcon} size="sm" color="inherit" />}
                  endContent={<Badge label={String(projects.length)} variant="blue" />}
                />
                <Button
                  label={shortEngineLabel}
                  variant="secondary"
                  size="sm"
                  onClick={() => setSettingsOpen(true)}
                  icon={<Icon icon={CpuChipIcon} size="sm" color="inherit" />}
                />
              </HStack>
            }
          />
        }
        banner={
          errorMsg ? (
            <Banner
              title="Backend Notice"
              description={errorMsg}
              status="error"
              collapsible={false}
            />
          ) : noticeMsg ? (
            <Banner
              title="Cloud Fallback Notice"
              description={noticeMsg}
              status="warning"
              collapsible={false}
            />
          ) : undefined
        }
      >
        <VStack gap={8}>
          {/* 1. Minimal Editorial Hero + 3D BrandForge Emblem + 3-Step Index */}
          <HeroSection
            onStartBrief={() => scrollToId('brief-studio')}
            onQuickDemo={() => runGenerate(brief)}
          />

          {/* 2. Interactive Brand Brief Studio */}
          <BriefStep
            brief={brief}
            setBrief={setBrief}
            onGenerate={() => runGenerate()}
            isGenerating={isGenerating}
            activeProvider={activeProviderKey}
            providerInfo={providerInfo}
            onQuickSwitchProvider={handleQuickSwitchProvider}
            onOpenSettings={() => setSettingsOpen(true)}
          />

          {/* Loading State Indicator (Swiss Hairline Spec Frame) */}
          {isGenerating && (
            <LayoutContent padding={6}>
              <div className="studio-column">
                <div
                  className="drafting-surface"
                  style={{
                    padding: '28px 24px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: 16,
                    flexWrap: 'wrap',
                  }}
                >
                  <HStack gap={3} vAlign="center">
                    <svg
                      className="spin-slow"
                      width="28"
                      height="28"
                      viewBox="0 0 28 28"
                      fill="none"
                      aria-hidden="true"
                    >
                      <circle
                        cx="14"
                        cy="14"
                        r="11"
                        stroke="#c87046"
                        strokeWidth="1.6"
                        strokeDasharray="18 10"
                      />
                    </svg>
                    <VStack gap={0.5}>
                      <span className="mono-label">
                        SYNTHESIZING // {shortEngineLabel}
                      </span>
                      <Heading level={3}>Building {brief.brand_name} marks...</Heading>
                    </VStack>
                  </HStack>
                  <span className="mono-label">
                    {brief.visual_style} · {brief.optional_symbols || 'balanced geometry'}
                  </span>
                </div>
              </div>
            </LayoutContent>
          )}

          {/* 3. Concept Comparison Gallery */}
          {activeProject && (
            <ConceptGallery
              project={activeProject}
              concepts={activeProject.concepts}
              selectedId={selectedConcept?.id}
              onSelect={(id) => {
                setSelectedConceptId(id);
                setTimeout(() => scrollToId('studio-inspector'), 100);
              }}
            />
          )}

          {/* 4. Live Refinement, Typography & Brand Kit Export Studio */}
          {activeProject && selectedConcept && (
            <StudioInspector
              project={activeProject}
              concept={selectedConcept}
              onRefine={handleRefine}
              isRefining={isRefining}
            />
          )}

          {/* 5. Architectural Index & Hairline Workbench Overview */}
          <ArchitecturalCapabilities
            onScrollBrief={() => scrollToId('brief-studio')}
            onOpenSettings={() => setSettingsOpen(true)}
            onScrollStudio={() =>
              scrollToId(selectedConcept ? 'studio-inspector' : 'brief-studio')
            }
            onOpenProjects={() => setHistoryOpen(true)}
          />
        </VStack>

        {/* 6. Editorial Full-Width Stretching Letters Footer */}
        <StretchingFooter
          hasProject={Boolean(activeProject)}
          hasStudio={Boolean(selectedConcept)}
          activeProvider={activeProviderKey}
          onSwitchProvider={handleQuickSwitchProvider}
          onOpenSettings={() => setSettingsOpen(true)}
          onOpenProjects={() => setHistoryOpen(true)}
          onScrollTo={scrollToId}
        />
      </AppShell>
      </div>

      <ModelSettingsModal
        isOpen={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        providerInfo={providerInfo}
        onSave={handleSaveProviders}
      />

      <HistoryDrawer
        isOpen={historyOpen}
        onClose={() => setHistoryOpen(false)}
        projects={projects}
        activeProjectId={activeProject?.id}
        onSelectProject={(proj) => {
          setActiveProject(proj);
          setSelectedConceptId(proj.concepts?.[0]?.id || null);
          setTimeout(() => scrollToId('concept-gallery'), 100);
        }}
        onDeleteProject={handleDeleteProject}
      />
    </Theme>
  );
}
