import {router, Stack, useLocalSearchParams} from 'expo-router';
import {useEffect, useState} from 'react';
import {ActivityIndicator, Alert, Image, Modal, Platform, ScrollView, StyleSheet, Text, ToastAndroid, TouchableOpacity, View,} from 'react-native';
import * as Clipboard from 'expo-clipboard';
import {SafeAreaView} from 'react-native-safe-area-context';
import {useAuth} from '@/contexts/AuthContext';
import {API_CONFIG} from '@/config/api';
import {useThemeColors} from '@/hooks/useThemeColors';
import {Ionicons} from '@expo/vector-icons';

interface AgentProfile {
  id: number;
  user_id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  bio: string;
  phone: string;
  license_number: string;
  specialties: string;
  languages: string;
  service_areas: string[];
  is_verified: boolean;
  profile_photo: string | null;
  agency: {
    id: number;
    name: string;
    logo: string | null;
  } | null;
  listings_count: number;
  properties_sold: number;
  created_at: string;
}

export default function AgentProfileScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { user, token } = useAuth();
  const colors = useThemeColors();

  const [agent, setAgent] = useState<AgentProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showContactModal, setShowContactModal] = useState(false);

  useEffect(() => {
    fetchAgentProfile();
  }, [id]);

  const fetchAgentProfile = async () => {
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AGENT_DETAIL(parseInt(id))}`, {
        headers: {
          'ngrok-skip-browser-warning': 'true',
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setAgent(data);
    } catch (err) {
      console.error('Error fetching agent profile:', err);
      setError('Failed to load agent profile');
    } finally {
      setLoading(false);
    }
  };

  const handleContactAgent = () => {
    if (!token) {
      Alert.alert(
        'Login Required',
        'Please log in to contact this agent',
        [
          { text: 'Cancel', style: 'cancel' },
          { text: 'Login', onPress: () => router.push('/(tabs)/profile') },
        ]
      );
      return;
    }

    setShowContactModal(true);
  };

  if (loading) {
    return (
      <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]} edges={['top']}>
        <View style={styles.centered}>
          <ActivityIndicator size="large" color={colors.tint} />
        </View>
      </SafeAreaView>
    );
  }

  if (error || !agent) {
    return (
      <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]} edges={['top']}>
        <View style={styles.centered}>
          <Text style={[styles.errorText, { color: colors.error }]}>
            {error || 'Agent not found'}
          </Text>
          <TouchableOpacity
            style={[styles.retryButton, { backgroundColor: colors.tint }]}
            onPress={() => router.back()}
          >
            <Text style={styles.retryButtonText}>Go Back</Text>
          </TouchableOpacity>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <>
      <Stack.Screen
        options={{
          title: `${agent.first_name} ${agent.last_name}`,
          headerStyle: {
            backgroundColor: colors.background,
          },
          headerTintColor: colors.text,
        }}
      />

      <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]} edges={['top']}>
        <ScrollView showsVerticalScrollIndicator={false}>
          {/* Profile Header */}
          <View style={[styles.profileHeader, { backgroundColor: colors.card }]}>
            <View style={styles.avatarContainer}>
              {agent.profile_photo ? (
                <Image source={{ uri: agent.profile_photo }} style={styles.avatar} />
              ) : (
                <View style={[styles.avatarPlaceholder, { backgroundColor: colors.inputBackground }]}>
                  <Ionicons name="person" size={48} color={colors.textSecondary} />
                </View>
              )}
              {agent.is_verified && (
                <View style={[styles.verifiedBadge, { backgroundColor: colors.success }]}>
                  <Ionicons name="checkmark" size={16} color="#fff" />
                </View>
              )}
            </View>
            {agent.username && (
              <Text style={[styles.agentName, { color: colors.text }]}>
                {agent.username}
              </Text>
            )}

            {agent.first_name && agent.last_name && (
              <Text style={[styles.agentName, { color: colors.textSecondary }]}>
                {agent.first_name} {agent.last_name}
              </Text>
            )}

            <View style={[styles.agentBadge, { backgroundColor: colors.tint }]}>
              <Text style={styles.agentText}>Real Estate Agent</Text>
            </View>

            <TouchableOpacity
              style={[styles.contactButton, { backgroundColor: colors.tint }]}
              onPress={handleContactAgent}
            >
              <Ionicons name="mail" size={20} color="#fff" />
              <Text style={styles.contactButtonText}>Contact Agent</Text>
            </TouchableOpacity>

            {agent.agency && (
              <View style={styles.agencyContainer}>
                {agent.agency.logo ? (
                  <Image source={{ uri: agent.agency.logo }} style={styles.agencyLogo} />
                ) : null}
                <Text style={[styles.agencyName, { color: colors.tint }]}>
                  {agent.agency.name}
                </Text>
              </View>
            )}

            {agent.license_number && (
              <Text style={[styles.licenseText, { color: colors.textSecondary }]}>
                License: {agent.license_number}
              </Text>
            )}
          </View>

          {/* Bio Section */}
          {agent.bio && (
            <View style={[styles.section, { backgroundColor: colors.card }]}>
              <Text style={[styles.sectionTitle, { color: colors.text }]}>About</Text>
              <Text style={[styles.bio, { color: colors.textSecondary }]}>
                {agent.bio}
              </Text>
            </View>
          )}

          {/* Professional Information */}
          <View style={[styles.section, { backgroundColor: colors.card }]}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>Professional Information</Text>

            {agent.specialties && (
              <View style={styles.infoSection}>
                <Text style={[styles.infoLabel, { color: colors.textSecondary }]}>Specialties</Text>
                <Text style={[styles.infoValue, { color: colors.text }]}>{agent.specialties}</Text>
              </View>
            )}

            {agent.languages && (
              <View style={styles.infoSection}>
                <Text style={[styles.infoLabel, { color: colors.textSecondary }]}>Languages</Text>
                <Text style={[styles.infoValue, { color: colors.text }]}>{agent.languages}</Text>
              </View>
            )}

            {agent.service_areas && agent.service_areas.length > 0 && (
              <View style={styles.infoSection}>
                <Text style={[styles.infoLabel, { color: colors.textSecondary }]}>Service Areas</Text>
                <Text style={[styles.infoValue, { color: colors.text }]}>
                  {agent.service_areas.join(', ')}
                </Text>
              </View>
            )}
          </View>

          {/* Statistics */}
          <View style={[styles.section, { backgroundColor: colors.card }]}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>Statistics</Text>

            <View style={styles.statsRow}>
              <View style={styles.statItem}>
                <Text style={[styles.statNumber, { color: colors.tint }]}>
                  {agent.listings_count}
                </Text>
                <Text style={[styles.statLabel, { color: colors.textSecondary }]}>
                  Properties Listed
                </Text>
              </View>

            </View>
          </View>

          {/* View Properties Button */}
          <View style={styles.section}>
            <TouchableOpacity
              style={[styles.viewPropertiesButton, { backgroundColor: colors.tint }]}
              onPress={() => router.push(`/(tabs)/properties?agent=${agent.username}`)}
            >
              <Ionicons name="home" size={20} color="#fff" />
              <Text style={styles.viewPropertiesButtonText}>View Properties by {agent.username}</Text>
            </TouchableOpacity>
          </View>
        </ScrollView>
      </SafeAreaView>

      {/* Contact Modal */}
      <Modal
        visible={showContactModal}
        animationType="slide"
        presentationStyle="pageSheet"
        onRequestClose={() => setShowContactModal(false)}
      >
        <SafeAreaView style={[styles.modalContainer, { backgroundColor: colors.background }]} edges={['top']}>
          <View style={[styles.modalHeader, { borderBottomColor: colors.border }]}>
            <TouchableOpacity onPress={() => setShowContactModal(false)}>
              <Text style={[styles.modalCloseText, { color: colors.textSecondary }]}>Close</Text>
            </TouchableOpacity>
            <Text style={[styles.modalTitle, { color: colors.text }]}>Contact Information</Text>
            <View style={styles.placeholder} />
          </View>

          <ScrollView style={styles.modalContent} showsVerticalScrollIndicator={false}>
            <View style={[styles.contactSection, { backgroundColor: colors.card }]}>
              {agent.email && (
                <View style={styles.contactRow}>
                  <Ionicons name="mail" size={20} color={colors.textSecondary} />
                  <View style={styles.contactInfo}>
                    <Text style={[styles.contactLabel, { color: colors.textSecondary }]}>Email</Text>
                    <Text style={[styles.contactValue, { color: colors.text }]}>{agent.email}</Text>
                  </View>
                  <TouchableOpacity
                    style={styles.copyButton}
                    onPress={async () => {
                      await Clipboard.setStringAsync(agent.email);
                      if (Platform.OS === 'android') {
                        ToastAndroid.show('Email copied', ToastAndroid.SHORT);
                      }
                    }}
                  >
                    <Ionicons name="copy-outline" size={20} color={colors.tint} />
                  </TouchableOpacity>
                </View>
              )}

              {agent.phone && (
                <View style={styles.contactRow}>
                  <Ionicons name="call" size={20} color={colors.textSecondary} />
                  <View style={styles.contactInfo}>
                    <Text style={[styles.contactLabel, { color: colors.textSecondary }]}>Phone</Text>
                    <Text style={[styles.contactValue, { color: colors.text }]}>{agent.phone}</Text>
                  </View>
                  <TouchableOpacity
                    style={styles.copyButton}
                    onPress={async () => {
                      await Clipboard.setStringAsync(agent.phone);
                      if (Platform.OS === 'android') {
                        ToastAndroid.show('Phone copied', ToastAndroid.SHORT);
                      }
                    }}
                  >
                    <Ionicons name="copy-outline" size={20} color={colors.tint} />
                  </TouchableOpacity>
                </View>
              )}

              {agent.agency && (
                <View style={styles.contactRow}>
                  <Ionicons name="business" size={20} color={colors.textSecondary} />
                  <View style={styles.contactInfo}>
                    <Text style={[styles.contactLabel, { color: colors.textSecondary }]}>Agency</Text>
                    <Text style={[styles.contactValue, { color: colors.text }]}>{agent.agency.name}</Text>
                  </View>
                </View>
              )}

              {agent.license_number && (
                <View style={styles.contactRow}>
                  <Ionicons name="card" size={20} color={colors.textSecondary} />
                  <View style={styles.contactInfo}>
                    <Text style={[styles.contactLabel, { color: colors.textSecondary }]}>License</Text>
                    <Text style={[styles.contactValue, { color: colors.text }]}>{agent.license_number}</Text>
                  </View>
                </View>
              )}
            </View>
          </ScrollView>
        </SafeAreaView>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  centered: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  profileHeader: {
    alignItems: 'center',
    padding: 24,
    margin: 16,
    borderRadius: 12,
  },
  avatarContainer: {
    marginBottom: 16,
  },
  avatar: {
    width: 120,
    height: 120,
    borderRadius: 60,
  },
  avatarPlaceholder: {
    width: 120,
    height: 120,
    borderRadius: 60,
    justifyContent: 'center',
    alignItems: 'center',
  },
  verifiedBadge: {
    position: 'absolute',
    bottom: 5,
    right: 5,
    width: 32,
    height: 32,
    borderRadius: 16,
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 3,
    borderColor: '#fff',
  },
  agentName: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  agentBadge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
    marginBottom: 16,
  },
  agentText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '600',
  },
  agencyContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginTop: 8,
  },
  agencyLogo: {
    width: 24,
    height: 24,
    borderRadius: 12,
  },
  agencyName: {
    fontSize: 16,
    fontWeight: '500',
  },
  licenseText: {
    fontSize: 14,
    fontStyle: 'italic',
    marginTop: 4,
  },
  infoSection: {
    marginTop: 16,
  },
  infoLabel: {
    fontSize: 14,
    fontWeight: '600',
    marginBottom: 4,
  },
  infoValue: {
    fontSize: 16,
    lineHeight: 22,
  },
  bio: {
    fontSize: 16,
    lineHeight: 24,
    textAlign: 'center',
  },
  section: {
    margin: 16,
    padding: 20,
    borderRadius: 12,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: '600',
    marginBottom: 16,
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    marginBottom: 12,
  },
  infoText: {
    fontSize: 16,
  },
  contactButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    paddingVertical: 12,
    paddingHorizontal: 24,
    borderRadius: 8,
    marginTop: 16,
    marginBottom: 16,
  },
  contactButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  statsRow: {
    flexDirection: 'row',
    justifyContent: 'space-around',
  },
  statItem: {
    alignItems: 'center',
  },
  statNumber: {
    fontSize: 28,
    fontWeight: 'bold',
  },
  statLabel: {
    fontSize: 14,
    marginTop: 4,
  },
  errorText: {
    fontSize: 16,
    marginBottom: 16,
  },
  retryButton: {
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8,
  },
  retryButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  viewPropertiesButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 16,
    paddingHorizontal: 24,
    borderRadius: 12,
    gap: 8,
  },
  viewPropertiesButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  // Modal styles
  modalContainer: {
    flex: 1,
  },
  modalHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
  },
  modalCloseText: {
    fontSize: 16,
  },
  modalTitle: {
    fontSize: 18,
    fontWeight: '600',
  },
  placeholder: {
    width: 50,
  },
  modalContent: {
    flex: 1,
    padding: 16,
  },
  contactSection: {
    padding: 20,
    borderRadius: 12,
  },
  contactRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 16,
    marginBottom: 20,
  },
  contactInfo: {
    flex: 1,
  },
  copyButton: {
    padding: 8,
  },
  contactLabel: {
    fontSize: 14,
    fontWeight: '600',
    marginBottom: 4,
  },
  contactValue: {
    fontSize: 16,
  },
});
