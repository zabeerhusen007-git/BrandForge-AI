import React from 'react';
import { Drawer, DrawerHeader } from '@astryxdesign/core/Drawer';
import { VStack, HStack, Layout } from '@astryxdesign/core/Layout';
import { Text, Heading } from '@astryxdesign/core/Text';
import { Card } from '@astryxdesign/core/Card';
import { Button } from '@astryxdesign/core/Button';
import { Badge } from '@astryxdesign/core/Badge';
import { Icon } from '@astryxdesign/core/Icon';
import { TrashIcon, ArrowUpRightIcon } from '@heroicons/react/24/outline';

export default function HistoryDrawer({
  isOpen,
  onClose,
  projects,
  activeProjectId,
  onSelectProject,
  onDeleteProject,
}) {
  return (
    <Drawer
      isOpen={isOpen}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      label="Saved Projects"
      side="end"
      width={420}
      padding={4}
    >
      <Layout
        header={
          <DrawerHeader
            title="Saved Projects"
            subtitle="Persisted in SQLite database"
            onOpenChange={onClose}
          />
        }
        content={
          <VStack gap={3}>
            {projects.length === 0 ? (
              <Card padding={5} variant="muted">
                <Text type="supporting" color="secondary" justify="center">
                  No saved projects yet. Generate your first brand brief to save it here.
                </Text>
              </Card>
            ) : (
              projects.map((p) => {
                const isActive = p.id === activeProjectId;
                const thumb = p.concepts?.[0]?.light_preview_url;
                return (
                  <Card
                    key={p.id}
                    padding={3}
                    variant={isActive ? 'blue' : 'default'}
                    elevation="low"
                  >
                    <HStack gap={3} vAlign="center">
                      {thumb && (
                        <img
                          src={thumb}
                          alt={p.brand_name}
                          className="squircle-icon"
                          style={{
                            width: 48,
                            height: 48,
                            objectFit: 'contain',
                            background: '#ffffff',
                            border: '1px solid rgba(0,0,0,0.08)',
                            flexShrink: 0,
                          }}
                        />
                      )}
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <VStack gap={0.5}>
                          <Heading level={4} maxLines={1}>
                            {p.brand_name}
                          </Heading>
                          <Text type="supporting" color="secondary" maxLines={1}>
                            {p.business_type}
                          </Text>
                          <HStack gap={1.5}>
                            <Badge label={`${p.concepts?.length || 0} concepts`} variant="neutral" />
                            <Badge label={p.provider_used} variant="blue" />
                          </HStack>
                        </VStack>
                      </div>
                      <HStack gap={1}>
                        <Button
                          label="Open"
                          size="sm"
                          variant="secondary"
                          isIconOnly
                          onClick={() => {
                            onSelectProject(p);
                            onClose();
                          }}
                          icon={<Icon icon={ArrowUpRightIcon} size="sm" color="inherit" />}
                        />
                        <Button
                          label="Delete"
                          size="sm"
                          variant="ghost"
                          isIconOnly
                          onClick={() => onDeleteProject(p.id)}
                          icon={<Icon icon={TrashIcon} size="sm" color="inherit" />}
                        />
                      </HStack>
                    </HStack>
                  </Card>
                );
              })
            )}
          </VStack>
        }
      />
    </Drawer>
  );
}
