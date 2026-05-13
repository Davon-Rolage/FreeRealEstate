import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Dimensions,
  FlatList,
  Image,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { API_CONFIG, ensureHttps } from '../../config/api';
import { useAuth } from '../../contexts/AuthContext';
import { useThemeColors } from '../../hooks/useThemeColors';

const { width: screenWidth } = Dimensions.get('window');

interface Property {
  id: number;
  title: string;
  slug: string;
  sale_price?: number;
  rent_price?: number;
  address?: string;
  city?: string;
  images: string[];
  property_type?: {
    name: string;
  };
  bedrooms?: number;
  bathrooms?: number;
  square_meters?: number;
  is_featured: boolean;
  listed_date: string;
}

interface StatCard {
  icon: keyof typeof Ionicons.glyphMap;
  label: string;
  value: string | number;
  color: string;
}

export default function HomeScreen() {
  const [numberOfProperties, setNumberOfProperties] = useState<number | null>(null);
  const [featuredProperties, setFeaturedProperties] = useState<Property[]>([]);
  const [recentProperties, setRecentProperties] = useState<Property[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { user, userStats, isLoading: authLoading, updateUserStats } = useAuth();
  const colors = useThemeColors();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      // Fetch property count, featured properties, and recent properties
      const [countResponse, featuredResponse, recentResponse] = await Promise.all([
        fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.PROPERTY_COUNT}`, {
          headers: { 'ngrok-skip-browser-warning': 'true' },
        }),
        fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.PROPERTIES_LIST}`, {
          headers: { 'ngrok-skip-browser-warning': 'true' },
        }),
        fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.RECENT_PROPERTIES}`, {
          headers: { 'ngrok-skip-browser-warning': 'true' },
        }),
      ]);

      if (countResponse.ok) {
        const countData = await countResponse.json();
        setNumberOfProperties(countData.count);
      }

      if (featuredResponse.ok) {
        const featuredData = await featuredResponse.json();
        // Filter for featured properties and limit to 5
        const featured = featuredData.results
          .filter((p: Property) => p.is_featured)
          .slice(0, 5);
        setFeaturedProperties(featured);
      }

      if (recentResponse.ok) {
        const recentData = await recentResponse.json();
        // Recent properties are already filtered and limited by the API
        setRecentProperties(recentData.results);
      }
    } catch (err) {
      console.error('Error fetching data:', err);
      setError('Failed to load data');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const onRefresh = async () => {
    setRefreshing(true);
    await Promise.all([
      fetchData(),
      user ? updateUserStats() : Promise.resolve()
    ]);
  };

  const renderFeaturedProperty = ({ item, showAddedDate = false }: { item: Property; showAddedDate?: boolean }) => {
    const price = item.sale_price || item.rent_price;
    const priceText = item.sale_price
      ? `฿${item.sale_price.toLocaleString()}`
      : `฿${item.rent_price?.toLocaleString()}/mo`;

    return (
      <TouchableOpacity
        style={[styles.featuredCard, { backgroundColor: colors.card }]}
        onPress={() => router.push(`/property/${item.id}`)}
      >
        <Image source={{ uri: ensureHttps(item.images[0] || 'https://via.placeholder.com/300') }} style={styles.featuredImage} />
        <View style={styles.featuredContent}>
          <Text style={[styles.featuredTitle, { color: colors.text }]} numberOfLines={1}>
            {item.title}
          </Text>
          <Text style={[styles.featuredPrice, { color: colors.tint }]}>{priceText}</Text>
          <View style={styles.featuredDetails}>
            {item.bedrooms && (
              <Text style={[styles.featuredDetail, { color: colors.textSecondary }]}>
                {item.bedrooms} bed{item.bedrooms > 1 ? 's' : ''}
              </Text>
            )}
            {item.bathrooms && (
              <Text style={[styles.featuredDetail, { color: colors.textSecondary }]}>
                {item.bathrooms} bath{item.bathrooms > 1 ? 's' : ''}
              </Text>
            )}
            {item.square_meters && (
              <Text style={[styles.featuredDetail, { color: colors.textSecondary }]}>
                {item.square_meters} m²
              </Text>
            )}
          </View>
          {showAddedDate && (
            <Text style={[styles.addedDate, { color: colors.textSecondary }]}>
              Added on {new Date(item.listed_date).toLocaleDateString('en-GB')}
            </Text>
          )}
        </View>
      </TouchableOpacity>
    );
  };

  const renderStatCard = ({ item }: { item: StatCard }) => (
    <View style={[styles.statCard, { backgroundColor: colors.card }]}>
      <Ionicons name={item.icon} size={24} color={item.color} />
      <Text style={[styles.statValue, { color: colors.text }]}>{item.value}</Text>
      <Text style={[styles.statLabel, { color: colors.textSecondary }]}>{item.label}</Text>
    </View>
  );

  const statCards: StatCard[] = [
    {
      icon: 'home-outline' as keyof typeof Ionicons.glyphMap,
      label: 'Total Properties',
      value: numberOfProperties || '---',
      color: colors.tint,
    },
    {
      icon: 'star-outline' as keyof typeof Ionicons.glyphMap,
      label: 'Featured',
      value: featuredProperties.length,
      color: '#ffc107',
    },
    {
      icon: 'time-outline' as keyof typeof Ionicons.glyphMap,
      label: 'Recently Added',
      value: recentProperties.length,
      color: colors.success,
    },
    ...(user ? [
      {
        icon: 'business-outline' as keyof typeof Ionicons.glyphMap,
        label: 'Your Properties',
        value: userStats?.properties_count || '0',
        color: colors.success,
      },
      {
        icon: 'heart-outline' as keyof typeof Ionicons.glyphMap,
        label: 'Favorites',
        value: userStats?.favorites_count || '0',
        color: colors.error,
      },
    ] : []),
  ];

  if (loading || authLoading) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <ActivityIndicator size="large" color={colors.tint} />
      </View>
    );
  }

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollContent}
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.tint} />
      }
      showsVerticalScrollIndicator={false}
    >
      {/* Error Banner */}
      {error && (
        <View style={[styles.errorBanner, { backgroundColor: colors.error + '20' }]}>
          <Ionicons name="warning-outline" size={20} color={colors.error} />
          <Text style={[styles.errorText, { color: colors.error }]}>{error}</Text>
          <TouchableOpacity style={styles.retryButton} onPress={fetchData}>
            <Ionicons name="refresh" size={18} color={colors.error} />
            <Text style={[styles.retryText, { color: colors.error }]}>Retry</Text>
          </TouchableOpacity>
        </View>
      )}

      {/* Hero Section */}
      <View style={[styles.heroSection, { backgroundColor: colors.background }]}>
        <View style={[styles.logoContainer, { backgroundColor: colors.card }]}>
          <Image source={require('../../assets/images/logo.png')} style={styles.logo} />
        </View>
        <Text style={[styles.brandName, { color: colors.text }]}>Freerealestate 99</Text>
        <Text style={[styles.heroTitle, { color: colors.text }]}>
          {user ? `Welcome back, ${user.first_name || user.username}!` : 'Find Your Dream Home'}
        </Text>
        <Text style={[styles.heroSubtitle, { color: colors.textSecondary }]}>
          Explore our collection of {numberOfProperties || 'many'} properties
        </Text>
        <TouchableOpacity
          style={[styles.searchButton, { backgroundColor: colors.tint }]}
          onPress={() => router.push('/(tabs)/properties')}
        >
          <Ionicons name="search" size={20} color="#fff" />
          <Text style={styles.searchButtonText}>Search Properties</Text>
        </TouchableOpacity>
      </View>

      {/* Stats Section */}
      <View style={styles.section}>
        <Text style={[styles.sectionTitle, { color: colors.text }]}>Overview</Text>
        <FlatList
          data={statCards}
          renderItem={renderStatCard}
          keyExtractor={(item, index) => index.toString()}
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.statsList}
        />
      </View>

      {/* Featured Properties Section */}
      {featuredProperties.length > 0 && (
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>Featured Properties</Text>
            <TouchableOpacity onPress={() => router.push('/(tabs)/properties')}>
              <Text style={[styles.seeAllText, { color: colors.tint }]}>See all</Text>
            </TouchableOpacity>
          </View>
          <FlatList
            data={featuredProperties}
            renderItem={renderFeaturedProperty}
            keyExtractor={(item) => item.id.toString()}
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.featuredList}
          />
        </View>
      )}

      {/* Recent Properties Section */}
      {recentProperties.length > 0 && (
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>Recently Added</Text>
            <TouchableOpacity onPress={() => router.push('/(tabs)/properties')}>
              <Text style={[styles.seeAllText, { color: colors.tint }]}>See all</Text>
            </TouchableOpacity>
          </View>
          <FlatList
            data={recentProperties}
            renderItem={({ item }) => renderFeaturedProperty({ item, showAddedDate: true })}
            keyExtractor={(item) => item.id.toString()}
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.featuredList}
          />
        </View>
      )}

      {/* Quick Actions - Only show for logged in users */}
      {user && (
        <View style={styles.section}>
          <Text style={[styles.sectionTitle, { color: colors.text }]}>Quick Actions</Text>
          <View style={styles.quickActions}>
            <TouchableOpacity
              style={[styles.quickAction, { backgroundColor: colors.card }]}
              onPress={() => router.push('/user-profile/favorites')}
            >
              <Ionicons name="heart" size={24} color={colors.error} />
              <Text style={[styles.quickActionText, { color: colors.text }]}>Favorites</Text>
            </TouchableOpacity>
            {(user.is_agent || user.is_superuser) && (
              <TouchableOpacity
                style={[styles.quickAction, { backgroundColor: colors.card }]}
                onPress={() => router.push('/user-profile/my-properties')}
              >
                <Ionicons name="business" size={24} color={colors.tint} />
                <Text style={[styles.quickActionText, { color: colors.text }]}>My Properties</Text>
              </TouchableOpacity>
            )}
          </View>
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  scrollContent: {
    paddingBottom: 20,
  },
  heroSection: {
    paddingTop: 60,
    paddingBottom: 40,
    paddingHorizontal: 20,
    alignItems: 'center',
  },
  logoContainer: {
    width: 140,
    height: 140,
    borderRadius: 70,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 5,
  },
  logo: {
    width: 100,
    height: 100,
    resizeMode: 'contain',
  },
  brandName: {
    fontSize: 32,
    fontWeight: 'bold',
    marginBottom: 10,
  },
  heroTitle: {
    fontSize: 24,
    fontWeight: '600',
    marginBottom: 6,
    textAlign: 'center',
  },
  heroSubtitle: {
    fontSize: 16,
    marginBottom: 24,
    textAlign: 'center',
  },
  searchButton: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 12,
    borderRadius: 25,
    alignSelf: 'flex-end',
    gap: 8,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  searchButtonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
  },
  section: {
    marginTop: 24,
    paddingHorizontal: 20,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    marginBottom: 16,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  seeAllText: {
    fontSize: 16,
    fontWeight: '600',
  },
  statsList: {
    paddingRight: 20,
  },
  statCard: {
    alignItems: 'center',
    padding: 20,
    borderRadius: 16,
    marginRight: 16,
    minWidth: 120,
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
  },
  statValue: {
    fontSize: 24,
    fontWeight: 'bold',
    marginTop: 8,
  },
  statLabel: {
    fontSize: 14,
    textAlign: 'center',
    marginTop: 4,
  },
  featuredList: {
    paddingRight: 20,
  },
  featuredCard: {
    width: 280,
    borderRadius: 16,
    marginRight: 16,
    elevation: 3,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.15,
    shadowRadius: 6,
  },
  featuredImage: {
    width: '100%',
    height: 160,
    borderTopLeftRadius: 16,
    borderTopRightRadius: 16,
  },
  featuredContent: {
    padding: 16,
  },
  featuredTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  featuredPrice: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  featuredDetails: {
    flexDirection: 'row',
    gap: 12,
  },
  featuredDetail: {
    fontSize: 14,
  },
  quickActions: {
    flexDirection: 'row',
    gap: 12,
  },
  quickAction: {
    flex: 1,
    alignItems: 'center',
    padding: 20,
    borderRadius: 16,
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
  },
  quickActionText: {
    fontSize: 14,
    fontWeight: '600',
    marginTop: 8,
  },
  addedDate: {
    fontSize: 12,
    marginTop: 8,
    fontStyle: 'italic',
  },
  errorBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 12,
    marginHorizontal: 20,
    marginTop: 12,
    borderRadius: 12,
    gap: 8,
  },
  errorText: {
    flex: 1,
    fontSize: 14,
    fontWeight: '500',
  },
  retryButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 8,
  },
  retryText: {
    fontSize: 14,
    fontWeight: '600',
  },
});
