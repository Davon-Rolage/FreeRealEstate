import React, { useState, useCallback, useEffect } from 'react';
import {Stack, useLocalSearchParams} from 'expo-router';
import PropertyList from '@/components/PropertyList';
import {API_CONFIG} from '@/config/api';
import {useThemeColors} from '@/hooks/useThemeColors';
import {StyleSheet, Text, TouchableOpacity, View} from 'react-native';
import {Ionicons} from '@expo/vector-icons';
import {useAuth} from '@/contexts/AuthContext';
import PropertyFilter from '@/components/PropertyFilter';

interface FilterState {
  keywords?: string;
  property_types?: number[];
  availabilities?: number[];
  min_sale_price?: string;
  max_sale_price?: string;
  min_rent_price?: string;
  max_rent_price?: string;
  bedrooms?: string;
  bathrooms?: string;
  square_meters?: string;
  minimum_lease_months?: string;
  furnished?: boolean;
  pet_friendly?: boolean;
  is_featured?: boolean;
  sort?: string;
}

export default function PropertiesScreen() {
  const colors = useThemeColors();
  const { token } = useAuth();
  const params = useLocalSearchParams<{ agent?: string }>();
  const [showFilter, setShowFilter] = useState(false);
  const [filters, setFilters] = useState<FilterState>({});
  const [activeFiltersCount, setActiveFiltersCount] = useState(0);

  // Handle agent filter from URL params
  useEffect(() => {
    if (params.agent) {
      setFilters(prev => ({ ...prev, user: params.agent }));
      setActiveFiltersCount(1);
    }
  }, [params.agent]);

  // Build API URL with filters
  const buildApiUrl = useCallback(() => {
    const baseUrl = `${API_CONFIG.BASE_URL}/properties/api/properties/`;
    const params = new URLSearchParams();
    
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        if (Array.isArray(value)) {
          value.forEach(v => params.append(key, v.toString()));
        } else {
          params.append(key, value.toString());
        }
      }
    });
    
    const queryString = params.toString();
    return queryString ? `${baseUrl}?${queryString}` : baseUrl;
  }, [filters]);

  // Count active filters
  const countActiveFilters = useCallback((filterState: FilterState) => {
    let count = 0;
    Object.entries(filterState).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        if (key === 'sort') return; // Don't count sort as a filter
        if (Array.isArray(value)) {
          if (value.length > 0) count++;
        } else if (typeof value === 'boolean') {
          if (value === true) count++;
        } else {
          count++;
        }
      }
    });
    return count;
  }, []);

  const handleApplyFilter = (newFilters: FilterState) => {
    setFilters(newFilters);
    setActiveFiltersCount(countActiveFilters(newFilters));
  };

  const handleResetFilter = () => {
    setFilters({});
    setActiveFiltersCount(0);
  };

  // Memoize the header right component
  const HeaderRight = React.useMemo(() => {
    return () => (
      <TouchableOpacity
        style={styles.filterButton}
        onPress={() => setShowFilter(true)}
      >
        <Ionicons name="filter" size={24} color={colors.tint} />
        {activeFiltersCount > 0 && (
          <View style={[styles.filterBadge, { backgroundColor: colors.tint }]}>
            <Text style={styles.filterBadgeText}>{activeFiltersCount}</Text>
          </View>
        )}
      </TouchableOpacity>
    );
  }, [activeFiltersCount, colors.tint]);

  return (
    <>
      <Stack.Screen
        options={{
          title: 'Properties',
          headerStyle: {
            backgroundColor: colors.background,
          },
          headerTintColor: colors.text,
          headerRight: HeaderRight,
        }}
      />
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <PropertyList
          endpoint={buildApiUrl()}
          authToken={token || undefined}
          emptyMessage="No properties found"
          showAgent={true}
        />
        
        <PropertyFilter
          visible={showFilter}
          onClose={() => setShowFilter(false)}
          onApply={handleApplyFilter}
          onReset={handleResetFilter}
          initialFilters={filters}
        />
      </View>
    </>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  filterButton: {
    marginRight: 16,
    position: 'relative',
  },
  filterBadge: {
    position: 'absolute',
    top: -8,
    right: -8,
    minWidth: 18,
    height: 18,
    borderRadius: 9,
    justifyContent: 'center',
    alignItems: 'center',
  },
  filterBadgeText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: 'bold',
    paddingHorizontal: 4,
  },
});