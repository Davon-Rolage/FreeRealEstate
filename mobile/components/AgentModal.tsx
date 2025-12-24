import React from 'react';
import {Image, Modal, StyleSheet, Text, TouchableOpacity, View,} from 'react-native';
import {useThemeColors} from '@/hooks/useThemeColors';
import {Ionicons} from '@expo/vector-icons';

interface AgentModalProps {
  visible: boolean;
  onClose: () => void;
  agent: {
    id: number;
    username: string;
    first_name?: string;
    last_name?: string;
    email?: string;
    bio?: string;
    phone?: string;
    location?: string;
    profile_picture?: string;
  };
}

export default function AgentModal({ visible, onClose, agent }: AgentModalProps) {
  const colors = useThemeColors();

  // If agent is null or undefined, don't render the modal
  if (!agent) {
    return null;
  }

  return (
    <Modal
      visible={visible}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={onClose}
    >
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        {/* Header */}
        <View style={[styles.header, { borderBottomColor: colors.border }]}>
          <TouchableOpacity onPress={onClose} style={styles.closeButton}>
            <Ionicons name="close" size={24} color={colors.text} />
          </TouchableOpacity>
          <Text style={[styles.headerTitle, { color: colors.text }]}>Agent Info</Text>
          <View style={styles.placeholder} />
        </View>

        {/* Content */}
        <View style={styles.content}>
          <View style={styles.avatarContainer}>
            {agent.profile_picture ? (
              <Image source={{ uri: agent.profile_picture }} style={styles.avatar} />
            ) : (
              <View style={[styles.avatarPlaceholder, { backgroundColor: colors.inputBackground }]}>
                <Ionicons name="person" size={48} color={colors.textSecondary} />
              </View>
            )}
          </View>

          <Text style={[styles.agentName, { color: colors.text }]}>
            {agent.first_name && agent.last_name
              ? `${agent.first_name} ${agent.last_name}`
              : agent.username}
          </Text>

          {agent.bio && (
            <Text style={[styles.bio, { color: colors.textSecondary }]}>{agent.bio}</Text>
          )}

          <View style={[styles.infoSection, { borderTopColor: colors.border }]}>
            {agent.email && (
              <View style={styles.infoRow}>
                <Ionicons name="mail" size={20} color={colors.textSecondary} />
                <Text style={[styles.infoText, { color: colors.text }]}>{agent.email}</Text>
              </View>
            )}

            {agent.phone && (
              <View style={styles.infoRow}>
                <Ionicons name="call" size={20} color={colors.textSecondary} />
                <Text style={[styles.infoText, { color: colors.text }]}>{agent.phone}</Text>
              </View>
            )}

            {agent.location && (
              <View style={styles.infoRow}>
                <Ionicons name="location" size={20} color={colors.textSecondary} />
                <Text style={[styles.infoText, { color: colors.text }]}>{agent.location}</Text>
              </View>
            )}
          </View>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
  },
  closeButton: {
    padding: 4,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: '600',
  },
  placeholder: {
    width: 32,
  },
  content: {
    flex: 1,
    padding: 20,
    alignItems: 'center',
  },
  avatarContainer: {
    marginBottom: 16,
  },
  avatar: {
    width: 100,
    height: 100,
    borderRadius: 50,
  },
  avatarPlaceholder: {
    width: 100,
    height: 100,
    borderRadius: 50,
    justifyContent: 'center',
    alignItems: 'center',
  },
  agentName: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  bio: {
    fontSize: 16,
    textAlign: 'center',
    marginBottom: 24,
    lineHeight: 24,
  },
  infoSection: {
    width: '100%',
    paddingTop: 20,
    borderTopWidth: 1,
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    marginBottom: 16,
  },
  infoText: {
    fontSize: 16,
  },
});
