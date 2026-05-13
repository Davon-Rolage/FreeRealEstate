import React, { useEffect, useState } from 'react';
import { router, Stack } from 'expo-router';
import {
  ActivityIndicator,
  Alert,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
  ViewStyle,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuth } from '@/contexts/AuthContext';
import { API_CONFIG } from '@/config/api';
import { useThemeColors } from '@/hooks/useThemeColors';
import { Ionicons } from '@expo/vector-icons';


interface DashboardStats {
  totalListings: number;
  activeListings: number;
  soldProperties: number;
  pendingInquiries: number;
  recentViews: number;
  favoriteCount: number;
}

interface RecentActivity {
  id: number;
  type: 'view' | 'inquiry' | 'favorite';
  message: string;
  timestamp: string;
}

export default function AgentDashboard() {
  const { token, user } = useAuth();
  const colors = useThemeColors();

  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentActivity, setRecentActivity] = useState<RecentActivity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) {
      router.push('/(tabs)/profile');
      return;
    }
    fetchDashboardData();
  }, [token]);

  const fetchDashboardData = async () => {
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AGENT_DASHBOARD}`, {
        headers: {
          'Authorization': `Token ${token}`,
          'ngrok-skip-browser-warning': 'true',
        },
      });

      if (!response.ok) {
        if (response.status === 403) {
          Alert.alert('Access Denied', 'You need to be a verified agent to access the dashboard.');
          router.back();
          return;
        }
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setStats(data.stats);
      setRecentActivity(data.recent_activity || []);
    } catch (err) {
      console.error('Error fetching dashboard data:', err);
      setError('Failed to load dashboard');
    } finally {
      setLoading(false);
    }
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

  if (error || !stats) {
    return (
      <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]} edges={['top']}>
        <View style={styles.centered}>
          <Text style={[styles.errorText, { color: colors.error }]}>
            {error || 'Failed to load dashboard'}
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
          title: 'Agent Dashboard',
          headerStyle: {
            backgroundColor: colors.background,
          },
          headerTintColor: colors.text,
        }}
      />

      <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]} edges={['top']}>
        <ScrollView showsVerticalScrollIndicator={false}>
          {/* Welcome Header */}
          <View style={[styles.welcomeHeader, { backgroundColor: colors.card }]}>
            <Text style={[styles.welcomeText, { color: colors.text }]}>
              Welcome back, {user?.first_name || 'Agent'}!
            </Text>
            <Text style={[styles.subtitle, { color: colors.textSecondary }]}>
              Here's your business overview
            </Text>
          </View>

          {/* Stats Grid */}
          <View style={styles.statsGrid}>
            <View style={[styles.statCard, { backgroundColor: colors.card }]}>
              <Ionicons name="home" size={24} color={colors.tint} />
              <Text style={[styles.statNumber, { color: colors.text }]}>{stats.totalListings}</Text>
              <Text style={[styles.statLabel, { color: colors.textSecondary }]}>Total Listings</Text>
            </View>

            <View style={[styles.statCard, { backgroundColor: colors.card }]}>
              <Ionicons name="checkmark-circle" size={24} color={colors.success} />
              <Text style={[styles.statNumber, { color: colors.text }]}>{stats.activeListings}</Text>
              <Text style={[styles.statLabel, { color: colors.textSecondary }]}>Active</Text>
            </View>

            <View style={[styles.statCard, { backgroundColor: colors.card }]}>
              <Ionicons name="trending-up" size={24} color={colors.success} />
              <Text style={[styles.statNumber, { color: colors.text }]}>{stats.soldProperties}</Text>
              <Text style={[styles.statLabel, { color: colors.textSecondary }]}>Sold</Text>
            </View>

            <View style={[styles.statCard, { backgroundColor: colors.card }]}>
              <Ionicons name="mail" size={24} color={colors.tint} />
              <Text style={[styles.statNumber, { color: colors.text }]}>{stats.pendingInquiries}</Text>
              <Text style={[styles.statLabel, { color: colors.textSecondary }]}>Inquiries</Text>
            </View>

            <View style={[styles.statCard, { backgroundColor: colors.card }]}>
              <Ionicons name="eye" size={24} color={colors.textSecondary} />
              <Text style={[styles.statNumber, { color: colors.text }]}>{stats.recentViews}</Text>
              <Text style={[styles.statLabel, { color: colors.textSecondary }]}>Views</Text>
            </View>

            <View style={[styles.statCard, { backgroundColor: colors.card }]}>
              <Ionicons name="heart" size={24} color={colors.error} />
              <Text style={[styles.statNumber, { color: colors.text }]}>{stats.favoriteCount}</Text>
              <Text style={[styles.statLabel, { color: colors.textSecondary }]}>Favorites</Text>
            </View>
          </View>

          {/* Quick Actions */}
          <View style={[styles.section, { backgroundColor: colors.card }]}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>Quick Actions</Text>
            <Text style={[styles.comingSoonText, { color: colors.textSecondary }]}>Coming soon</Text>
            
            <TouchableOpacity
              style={[styles.actionButton, { backgroundColor: colors.card, borderColor: colors.border, borderWidth: 1 }]}
              disabled={true}
            >
              <Ionicons name="add-circle" size={20} color={colors.textSecondary} />
              <Text style={[styles.actionButtonTextSecondary, { color: colors.textSecondary }]}>Add New Listing</Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={[styles.actionButton, { backgroundColor: colors.card, borderColor: colors.border, borderWidth: 1 }]}
              disabled={true}
            >
              <Ionicons name="list" size={20} color={colors.textSecondary} />
              <Text style={[styles.actionButtonTextSecondary, { color: colors.textSecondary }]}>View My Listings</Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={[styles.actionButton, { backgroundColor: colors.card, borderColor: colors.border, borderWidth: 1 }]}
              disabled={true}
            >
              <Ionicons name="person" size={20} color={colors.textSecondary} />
              <Text style={[styles.actionButtonTextSecondary, { color: colors.textSecondary }]}>Edit Profile</Text>
            </TouchableOpacity>
          </View>

          {/* Recent Activity */}
          {recentActivity.length > 0 && (
            <View style={[styles.section, { backgroundColor: colors.card }]}>
              <Text style={[styles.sectionTitle, { color: colors.text }]}>Recent Activity</Text>
              
              {recentActivity.map((activity) => (
                <View key={activity.id} style={styles.activityItem}>
                  <View style={styles.activityIcon}>
                    {activity.type === 'view' && <Ionicons name="eye" size={16} color={colors.info} />}
                    {activity.type === 'inquiry' && <Ionicons name="mail" size={16} color={colors.warning} />}
                    {activity.type === 'favorite' && <Ionicons name="heart" size={16} color={colors.error} />}
                  </View>
                  <View style={styles.activityContent}>
                    <Text style={[styles.activityMessage, { color: colors.text }]}>{activity.message}</Text>
                    <Text style={[styles.activityTime, { color: colors.textSecondary }]}>
                      {new Date(activity.timestamp).toLocaleDateString()}
                    </Text>
                  </View>
                </View>
              ))}
            </View>
          )}
        </ScrollView>
      </SafeAreaView>
    </>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  } as ViewStyle,
  centered: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  welcomeHeader: {
    padding: 20,
    margin: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  welcomeText: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 16,
  },
  statsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingHorizontal: 8,
    justifyContent: 'space-between',
  },
  statCard: {
    width: '30%',
    padding: 16,
    borderRadius: 12,
    alignItems: 'center',
    marginBottom: 12,
    backgroundColor: '#fff',
  },
  statNumber: {
    fontSize: 24,
    fontWeight: 'bold',
    marginVertical: 4,
  },
  statLabel: {
    fontSize: 12,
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
  actionButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    paddingVertical: 12,
    paddingHorizontal: 20,
    borderRadius: 8,
    marginBottom: 12,
  },
  actionButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  actionButtonTextSecondary: {
    fontSize: 16,
    fontWeight: '600',
  },
  comingSoonText: {
    fontSize: 14,
    fontStyle: 'italic',
    marginBottom: 16,
    textAlign: 'center',
  },
  activityItem: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 12,
    marginBottom: 16,
  },
  activityIcon: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#f0f0f0',
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: 2,
  },
  activityContent: {
    flex: 1,
  },
  activityMessage: {
    fontSize: 14,
    marginBottom: 4,
  },
  activityTime: {
    fontSize: 12,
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
