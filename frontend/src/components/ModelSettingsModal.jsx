import React, { useEffect, useState } from 'react';
import { Dialog, DialogHeader } from '@astryxdesign/core/Dialog';
import { VStack, HStack } from '@astryxdesign/core/Layout';
import { Text } from '@astryxdesign/core/Text';
import { Button } from '@astryxdesign/core/Button';
import { Badge } from '@astryxdesign/core/Badge';
import { Banner } from '@astryxdesign/core/Banner';
import { TextInput } from '@astryxdesign/core/TextInput';
import { Selector } from '@astryxdesign/core/Selector';
import { Collapsible } from '@astryxdesign/core/Collapsible';
import { Card } from '@astryxdesign/core/Card';
import { testProviderConnection } from '../api';

export default function ModelSettingsModal({ isOpen, onClose, providerInfo, onSave }) {
  const [selected, setSelected] = useState('local_vector');
  const [hfToken, setHfToken] = useState('');
  const [hfImageModel, setHfImageModel] = useState('black-forest-labs/FLUX.1-schnell');
  const [geminiKey, setGeminiKey] = useState('');
  const [geminiImageModel, setGeminiImageModel] = useState('gemini-2.0-flash-exp-image-generation');
  const [openaiKey, setOpenaiKey] = useState('');
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [modalError, setModalError] = useState('');
  const [testResult, setTestResult] = useState('');

  useEffect(() => {
    if (isOpen && providerInfo) {
      const current = providerInfo.active_provider || providerInfo.default_provider || 'local_vector';
      setSelected(current);
      setHfImageModel(
        providerInfo.providers?.huggingface?.image_model || 'black-forest-labs/FLUX.1-schnell'
      );
      setGeminiImageModel(
        providerInfo.providers?.gemini?.image_model || 'gemini-2.0-flash-exp-image-generation'
      );
      setModalError('');
      setTestResult('');
    }
  }, [isOpen, providerInfo]);

  const providers = providerInfo?.providers || {};

  const buildPayload = () => {
    const payload = {
      default_provider: selected,
      hf_image_model: hfImageModel,
      gemini_image_model: geminiImageModel,
    };
    if (hfToken.trim()) payload.hf_token = hfToken.trim();
    if (geminiKey.trim()) payload.gemini_api_key = geminiKey.trim();
    if (openaiKey.trim()) payload.openai_api_key = openaiKey.trim();
    return payload;
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setModalError('');
    setTestResult('');
    setSaving(true);
    try {
      await onSave(buildPayload());
      onClose();
    } catch (err) {
      setModalError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async () => {
    setModalError('');
    setTestResult('');
    setTesting(true);
    try {
      await onSave(buildPayload());
      const res = await testProviderConnection(selected);
      setTestResult(res.detail || 'Connection verified');
    } catch (err) {
      setModalError(err.message);
    } finally {
      setTesting(false);
    }
  };

  const localModels = [
    {
      key: 'local_vector',
      title: 'Vector Architect',
      desc: 'TF-IDF semantic brief planner + crisp 4× SSAA vector geometry, cutouts, outlines & SVG.',
    },
    {
      key: 'local_generative',
      title: 'Generative Mesh AI',
      desc: 'TF-IDF aesthetic planner + layered glassmorphic aura & luminous squircle synthesizer.',
    },
    {
      key: 'local_abstract',
      title: 'Poly Abstract Studio',
      desc: 'TF-IDF geometric planner + kinetic radial shards & faceted medallion marks.',
    },
  ];

  const cloudModels = [
    {
      key: 'huggingface',
      title: 'Hugging Face Cloud (Qwen2.5 + FLUX.1 / SDXL)',
      desc: 'Remote cloud inference using your HF_TOKEN.',
      configured: providers.huggingface?.configured || Boolean(hfToken.trim()),
    },
    {
      key: 'gemini',
      title: 'Google Gemini & Imagen Cloud',
      desc: 'Google AI Studio inference using your GEMINI_API_KEY.',
      configured: providers.gemini?.configured || Boolean(geminiKey.trim()),
    },
    {
      key: 'openai',
      title: 'OpenAI GPT-4o-mini & DALL·E 3',
      desc: 'OpenAI cloud synthesis using your OPENAI_API_KEY.',
      configured: providers.openai?.configured || Boolean(openaiKey.trim()),
    },
  ];

  return (
    <Dialog
      isOpen={isOpen}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      width={600}
      purpose="form"
      padding={5}
    >
      <form onSubmit={handleSave}>
        <VStack gap={4}>
          <DialogHeader
            title="AI Model Pipeline"
            subtitle="Built-in models run locally with zero API keys"
            onOpenChange={onClose}
          />

          {modalError && (
            <Banner title="Configuration Error" description={modalError} status="error" collapsible={false} />
          )}

          {testResult && (
            <Banner title="Model Ready" description={testResult} status="success" collapsible={false} />
          )}

          <VStack gap={2}>
            <Text type="supporting" weight="semibold">
              Built-in Models (Zero-Key • Ready)
            </Text>
            {localModels.map((item) => (
              <Card
                key={item.key}
                padding={3}
                variant={selected === item.key ? 'blue' : 'muted'}
              >
                <label style={{ display: 'flex', alignItems: 'flex-start', gap: 10, cursor: 'pointer' }}>
                  <input
                    type="radio"
                    name="provider"
                    checked={selected === item.key}
                    onChange={() => {
                      setSelected(item.key);
                      setModalError('');
                      setTestResult('');
                    }}
                    style={{ marginTop: 4 }}
                  />
                  <VStack gap={1}>
                    <HStack gap={2} vAlign="center">
                      <Text type="body" weight="semibold">
                        {item.title}
                      </Text>
                      <Badge label="Ready" variant="green" />
                    </HStack>
                    <Text type="supporting" color="secondary">
                      {item.desc}
                    </Text>
                  </VStack>
                </label>
              </Card>
            ))}
          </VStack>

          <Collapsible
            trigger={
              <Text type="body" weight="semibold">
                Connect External Cloud Diffusion APIs (Optional)
              </Text>
            }
            defaultIsOpen={['huggingface', 'gemini', 'openai'].includes(selected)}
          >
            <VStack gap={3}>
              {cloudModels.map((item) => (
                <Card
                  key={item.key}
                  padding={3}
                  variant={selected === item.key ? 'blue' : 'muted'}
                >
                  <label style={{ display: 'flex', alignItems: 'flex-start', gap: 10, cursor: 'pointer' }}>
                    <input
                      type="radio"
                      name="provider"
                      checked={selected === item.key}
                      onChange={() => {
                        setSelected(item.key);
                        setModalError('');
                        setTestResult('');
                      }}
                      style={{ marginTop: 4 }}
                    />
                    <VStack gap={1}>
                      <HStack gap={2} vAlign="center">
                        <Text type="body" weight="semibold">
                          {item.title}
                        </Text>
                        {item.configured && <Badge label="Connected" variant="green" />}
                      </HStack>
                      <Text type="supporting" color="secondary">
                        {item.desc}
                      </Text>
                    </VStack>
                  </label>
                </Card>
              ))}

              {selected === 'huggingface' && (
                <VStack gap={3}>
                  <TextInput
                    label="Hugging Face Token"
                    type="password"
                    placeholder={providers.huggingface?.configured ? 'Saved (enter to replace)' : 'hf_...'}
                    value={hfToken}
                    onChange={setHfToken}
                  />
                  <Selector
                    label="Hugging Face Image Model"
                    value={hfImageModel}
                    onChange={(v) => setHfImageModel(v || 'black-forest-labs/FLUX.1-schnell')}
                    options={[
                      { value: 'black-forest-labs/FLUX.1-schnell', label: 'FLUX.1-schnell' },
                      { value: 'stabilityai/stable-diffusion-xl-base-1.0', label: 'SDXL Base 1.0' },
                    ]}
                  />
                </VStack>
              )}

              {selected === 'gemini' && (
                <VStack gap={3}>
                  <TextInput
                    label="Google Gemini API Key"
                    type="password"
                    placeholder={providers.gemini?.configured ? 'Saved (enter to replace)' : 'AIza...'}
                    value={geminiKey}
                    onChange={setGeminiKey}
                  />
                  <Selector
                    label="Gemini Image Model"
                    value={geminiImageModel}
                    onChange={(v) => setGeminiImageModel(v || 'gemini-2.0-flash-exp-image-generation')}
                    options={[
                      { value: 'gemini-2.0-flash-exp-image-generation', label: 'Gemini 2.0 Flash Image' },
                      { value: 'imagen-3.0-generate-002', label: 'Imagen 3.0' },
                    ]}
                  />
                </VStack>
              )}

              {selected === 'openai' && (
                <TextInput
                  label="OpenAI API Key"
                  type="password"
                  placeholder={providers.openai?.configured ? 'Saved (enter to replace)' : 'sk-...'}
                  value={openaiKey}
                  onChange={setOpenaiKey}
                />
              )}
            </VStack>
          </Collapsible>

          <HStack gap={2} hAlign="between" vAlign="center" wrap="wrap">
            <Button
              label={testing ? 'Testing...' : 'Test Model'}
              variant="secondary"
              isLoading={testing}
              isDisabled={saving}
              onClick={handleTest}
            />
            <HStack gap={2}>
              <Button label="Cancel" variant="ghost" onClick={onClose} />
              <Button
                type="submit"
                label={saving ? 'Applying...' : 'Use Selected Model'}
                variant="primary"
                isLoading={saving}
                isDisabled={testing}
              />
            </HStack>
          </HStack>
        </VStack>
      </form>
    </Dialog>
  );
}
