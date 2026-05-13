import {router, Stack} from 'expo-router';
import {useAuth} from '@/contexts/AuthContext';
import {useEffect, useState} from 'react';
import {ActivityIndicator, RefreshControl, ScrollView, StyleSheet, Text, TouchableOpacity, View,} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {useThemeColors} from '@/hooks/useThemeColors';
import {Ionicons} from '@expo/vector-icons';
import {API_CONFIG} from '@/config/api';

interface DashboardStats {
  total_properties: number;
  active_listings: number;
  sold_properties: number;
  total_views: number;
  average_price: number;
  recent_inquiries: number;
}

export default function DashboardScreen() {
  const { user, token } = useAuth();
  const colors = useThemeColors();
  
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    if ((user?.is_agent || user?.is_superuser) && token) {
      fetchDashboardStats();
    }
  }, [user, token]);

  const fetchDashboardStats = async () => {
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AGENT_DASHBOARD}`, {
        headers: {
          'Authorization': `Token ${token}`,
          'Content-Type': 'application/json',
          'ngrok-skip-browser-warning': 'true',
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setStats(data);
      setError(null);
    } catch (err) {
      console.error('Error fetching dashboard stats:', err);
      setError('Failed to load dashboard data');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const onRefresh = () => {
    setRefreshing(true);
    fetchDashboardStats();
  };

  // Redirect if not logged in or not an agent
  if (!user || !token) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <Text style={[styles.message, { color: colors.text }]}>
          Please log in to view your dashboard
        </Text>
      </View>
    );
  }

  if (!user.is_agent && !user.is_superuser) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <Text style={[styles.message, { color: colors.text }]}>
          This feature is only available for real estate agents
        </Text>
      </View>
    );
  }

  if (loading) {
    return (
      <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]} edges={['top']}>
        <View style={styles.centered}>
          <ActivityIndicator size="large" color={colors.tint} />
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
        <ScrollView 
          showsVerticalScrollIndicator={false}
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={onRefresh}
              tintColor={colors.tint}
              colors={[colors.tint]}
            />
          }
        >
          {error ? (
            <View style={styles.errorContainer}>
              <Text style={[styles.errorText, { color: colors.error }]}>{error}</Text>
              <TouchableOpacity
                style={[styles.retryButton, { backgroundColor: colors.tint }]}
                onPress={fetchDashboardStats}
              >
                <Text style={styles.retryButtonText}>Retry</Text>
              </TouchableOpacity>
            </View>
          ) : stats ? (
            <>
              {/* Welcome Section */}
              <View style={[styles.welcomeSection, { backgroundColor: colors.card }]}>
                <Text style={[styles.welcomeText, { color: colors.text }]}>
                  Welcome back, {user.first_name}!
                </Text>
                <Text style={[styles.subtitle, { color: colors.textSecondary }]}>
                  Here's your property performance overview
                </Text>
              </View>

              {/* Stats Grid */}
              <View style={styles.statsGrid}>
                <View style={[styles.statCard, { backgroundColor: colors.card }]}>
                  <Ionicons name="home" size={24} color={colors.tint} />
                  <Text style={[styles.statNumber, { color: colors.text }]}>
                    {stats.total_properties}
                  </Text>
                  <Text style={[styles.statLabel, { color: colors.textSecondary }]}>
                    Total Properties
                  </Text>
                </View>

                <View style={[styles.statCard, { backgroundColor: colors.card }]}>
                  <Ionicons name="checkmark-circle" size={24} color="#10b981" />
                  <Text style={[styles.statNumber, { color: colors.text }]}>
                    {stats.active_listings}
                  </Text>
                  <Text style={[styles.statLabel, { color: colors.textSecondary }]}>
                    Active Listings
                  </Text>
                </View>

                <View style={[styles.statCard, { backgroundColor: colors.card }]}>
                  <Ionicons name="cash" size={24} color="#f59e0b" />
                  <Text style={[styles.statNumber, { color: colors.text }]}>
                    {stats.sold_properties}
                  </Text>
                  <Text style={[styles.statLabel, { color: colors.textSecondary }]}>
                    Sold Properties
                  </Text>
                </View>

                <View style={[styles.statCard, { backgroundColor: colors.card }]}>
                  <Ionicons name="eye" size={24} color="#8b5cf6" />
                  <Text style={[styles.statNumber, { color: colors.text }]}>
                    {stats.total_views}
                  </Text>
                  <Text style={[styles.statLabel, { color: colors.textSecondary }]}>
                    Total Views
                  </Text>
                </View>

                <View style={[styles.statCard, { backgroundColor: colors.card }]}>
                  <Ionicons name="pricetag" size={24} color="#ef4444" />
                  <Text style={[styles.statNumber, { color: colors.text }]}>
                    ${stats.average_price.toLocaleString()}
                  </Text>
                  <Text style={[styles.statLabel, { color: colors.textSecondary }]}>
                    Average Price
                  </Text>
                </View>

                <View style={[styles.statCard, { backgroundColor: colors.card }]}>
                  <Ionicons name="mail" size={24} color="#06b6d4" />
                  <Text style={[styles.statNumber, { color: colors.text }]}>
                    {stats.recent_inquiries}
                  </Text>
                  <Text style={[styles.statLabel, { color: colors.textSecondary }]}>
                    New Inquiries
                  </Text>
                </View>
              </View>

              {/* Quick Actions */}
              <View style={[styles.section, { backgroundColor: colors.card }]}>
                <Text style={[styles.sectionTitle, { color: colors.text }]}>
                  Quick Actions
                </Text>
                
                <TouchableOpacity
                  style={[styles.actionButton, { backgroundColor: colors.inputBackground, borderColor: colors.border }]}
                  onPress={() => router.push('/user-profile/my-properties')}
                >
                  <Ionicons name="list" size={20} color={colors.tint} />
                  <View style={styles.actionContent}>
                    <Text style={[styles.actionTitle, { color: colors.text }]}>
                      Manage Listings
                    </Text>
                    <Text style={[styles.actionSubtitle, { color: colors.textSecondary }]}>
                      View and edit your properties
                    </Text>
                  </View>
                  <Ionicons name="chevron-forward" size={20} color={colors.textSecondary} />
                </TouchableOpacity>

                <TouchableOpacity
                  style={[styles.actionButton, { backgroundColor: colors.inputBackground, borderColor: colors.border }]}
                  onPress={() => {}}
                >
                  <Ionicons name="add-circle" size={20} color={colors.tint} />
                  <View style={styles.actionContent}>
                    <Text style={[styles.actionTitle, { color: colors.text }]}>
                      Add New Property
                    </Text>
                    <Text style={[styles.actionSubtitle, { color: colors.textSecondary }]}>
                      List a new property for sale/rent
                    </Text>
                  </View>
                  <Ionicons name="chevron-forward" size={20} color={colors.textSecondary} />
                </TouchableOpacity>

                <TouchableOpacity
                  style={[styles.actionButton, styles.lastActionButton, { backgroundColor: colors.inputBackground, borderColor: colors.border }]}
                  onPress={() => {}}
                >
                  <Ionicons name="bar-chart" size={20} color={colors.tint} />
                  <View style={styles.actionContent}>
                    <Text style={[styles.actionTitle, { color: colors.text }]}>
                      View Analytics
                    </Text>
                    <Text style={[styles.actionSubtitle, { color: colors.textSecondary }]}>
                      Detailed performance insights
                    </Text>
                  </View>
                  <Ionicons name="chevron-forward" size={20} color={colors.textSecondary} />
                </TouchableOpacity>
              </View>
            </>
          ) : null}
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
  welcomeSection: {
    padding: 24,
    margin: 16,
    borderRadius: 12,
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
    padding: 8,
    justifyContent: 'space-between',
  },
  statCard: {
    width: '48%',
    padding: 20,
    borderRadius: 12,
    alignItems: 'center',
    marginBottom: 16,
  },
  statNumber: {
    fontSize: 28,
    fontWeight: 'bold',
    marginTop: 8,
    marginBottom: 4,
  },
  statLabel: {
    fontSize: 14,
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
    padding: 16,
    borderRadius: 8,
    borderWidth: 1,
    marginBottom: 12,
  },
  lastActionButton: {
    marginBottom: 0,
  },
  actionContent: {
    flex: 1,
    marginLeft: 12,
  },
  actionTitle: {
    fontSize: 16,
    fontWeight: '600',
    marginBottom: 2,
  },
  actionSubtitle: {
    fontSize: 14,
  },
  message: {
    fontSize: 16,
    textAlign: 'center',
  },
  errorContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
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
