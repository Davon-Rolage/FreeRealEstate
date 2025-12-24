import {router, Stack, useLocalSearchParams} from 'expo-router';
import {useEffect, useState} from 'react';
import {ActivityIndicator, Alert, Image, ScrollView, StyleSheet, Text, TouchableOpacity, View,} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {useAuth} from '@/contexts/AuthContext';
import {API_CONFIG} from '@/config/api';
import {useThemeColors} from '@/hooks/useThemeColors';
import {Ionicons} from '@expo/vector-icons';
import PropertyList from '@/components/PropertyList';

interface AgentProfile {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  bio?: string;
  phone?: string;
  location?: string;
  profile_picture?: string;
  is_agent: boolean;
  date_joined: string;
  stats?: {
    properties_count: number;
    avg_rating?: number;
    total_reviews?: number;
  };
}

export default function AgentProfileScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { user, token } = useAuth();
  const colors = useThemeColors();
  
  const [agent, setAgent] = useState<AgentProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchAgentProfile();
  }, [id]);

  const fetchAgentProfile = async () => {
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}/accounts/api/users/${id}/`, {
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
      Alert.alert('Login Required', 'Please log in to contact this agent');
      router.push('/profile');
      return;
    }

    // TODO: Implement contact functionality
    Alert.alert('Contact Agent', 'Contact functionality will be implemented soon');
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
              {agent.profile_picture ? (
                <Image source={{ uri: agent.profile_picture }} style={styles.avatar} />
              ) : (
                <View style={[styles.avatarPlaceholder, { backgroundColor: colors.inputBackground }]}>
                  <Ionicons name="person" size={48} color={colors.textSecondary} />
                </View>
              )}
            </View>
            
            <Text style={[styles.agentName, { color: colors.text }]}>
              {agent.first_name} {agent.last_name}
            </Text>
            
            <View style={[styles.agentBadge, { backgroundColor: colors.tint }]}>
              <Text style={styles.agentText}>Real Estate Agent</Text>
            </View>
            
            {agent.bio && (
              <Text style={[styles.bio, { color: colors.textSecondary }]}>
                {agent.bio}
              </Text>
            )}
          </View>

          {/* Contact Information */}
          <View style={[styles.section, { backgroundColor: colors.card }]}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>Contact Information</Text>
            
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
            
            <TouchableOpacity
              style={[styles.contactButton, { backgroundColor: colors.tint }]}
              onPress={handleContactAgent}
            >
              <Ionicons name="mail" size={20} color="#fff" />
              <Text style={styles.contactButtonText}>Contact Agent</Text>
            </TouchableOpacity>
          </View>

          {/* Statistics */}
          {agent.stats && (
            <View style={[styles.section, { backgroundColor: colors.card }]}>
              <Text style={[styles.sectionTitle, { color: colors.text }]}>Statistics</Text>
              
              <View style={styles.statsRow}>
                <View style={styles.statItem}>
                  <Text style={[styles.statNumber, { color: colors.tint }]}>
                    {agent.stats.properties_count}
                  </Text>
                  <Text style={[styles.statLabel, { color: colors.textSecondary }]}>
                    Properties Listed
                  </Text>
                </View>
                
                {agent.stats.avg_rating && (
                  <View style={styles.statItem}>
                    <Text style={[styles.statNumber, { color: colors.tint }]}>
                      {agent.stats.avg_rating.toFixed(1)}
                    </Text>
                    <Text style={[styles.statLabel, { color: colors.textSecondary }]}>
                      Average Rating
                    </Text>
                  </View>
                )}
                
                {agent.stats.total_reviews && (
                  <View style={styles.statItem}>
                    <Text style={[styles.statNumber, { color: colors.tint }]}>
                      {agent.stats.total_reviews}
                    </Text>
                    <Text style={[styles.statLabel, { color: colors.textSecondary }]}>
                      Reviews
                    </Text>
                  </View>
                )}
              </View>
            </View>
          )}

          {/* Agent's Properties */}
          <View style={styles.section}>
            <Text style={[styles.sectionTitle, { color: colors.text, marginBottom: 16 }]}>
              Properties by {agent.first_name}
            </Text>
            <PropertyList
              endpoint={`${API_CONFIG.BASE_URL}/properties/api/properties/?user=${id}`}
              emptyMessage="This agent hasn't listed any properties yet"
              showAgent={false}
            />
          </View>
        </ScrollView>
      </SafeAreaView>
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
});
