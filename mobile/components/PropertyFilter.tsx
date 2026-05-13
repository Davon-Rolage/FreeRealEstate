import React, { useState, useEffect, useRef } from 'react';
import {
  Modal,
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  TextInput,
  Animated,
  Dimensions,
  ActivityIndicator,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useThemeColors } from '@/hooks/useThemeColors';
import { API_CONFIG } from '@/config/api';

// Types for filter options
interface PropertyType {
  id: number;
  name: string;
}

interface Availability {
  id: number;
  name: string;
  code: string;
}

interface FilterState {
  keywords: string;
  property_types: number[];
  availabilities: number[];
  min_sale_price: string;
  max_sale_price: string;
  min_rent_price: string;
  max_rent_price: string;
  bedrooms: string;
  bathrooms: string;
  square_meters: string;
  minimum_lease_months: string;
  furnished: boolean;
  pet_friendly: boolean;
  is_featured: boolean;
  sort: string;
}

interface PropertyFilterProps {
  visible: boolean;
  onClose: () => void;
  onApply: (filters: Partial<FilterState>) => void;
  onReset: () => void;
  initialFilters?: Partial<FilterState>;
  loading?: boolean;
}

const { height: SCREEN_HEIGHT } = Dimensions.get('window');

const SORT_OPTIONS = [
  { value: '-created_at', label: 'Newest First' },
  { value: 'created_at', label: 'Oldest First' },
  { value: 'sale_price_low', label: 'Price (Low to High)' },
  { value: 'sale_price_high', label: 'Price (High to Low)' },
  { value: 'rent_price_low', label: 'Rent (Low to High)' },
  { value: 'rent_price_high', label: 'Rent (High to Low)' },
  { value: 'bedrooms', label: 'Most Bedrooms' },
  { value: 'bathrooms', label: 'Most Bathrooms' },
  { value: 'square_meters', label: 'Largest Area' },
];

const BEDROOM_OPTIONS = ['Any', '1', '2', '3', '4', '5+'];
const BATHROOM_OPTIONS = ['Any', '1', '2', '3', '4+'];

export default function PropertyFilter({
  visible,
  onClose,
  onApply,
  onReset,
  initialFilters = {},
  loading = false,
}: PropertyFilterProps) {
  const colors = useThemeColors();
  const [filters, setFilters] = useState<FilterState>({
    keywords: '',
    property_types: [],
    availabilities: [],
    min_sale_price: '',
    max_sale_price: '',
    min_rent_price: '',
    max_rent_price: '',
    bedrooms: '',
    bathrooms: '',
    square_meters: '',
    minimum_lease_months: '',
    furnished: false,
    pet_friendly: false,
    is_featured: false,
    sort: '-created_at',
    ...initialFilters,
  });

  const [propertyTypes, setPropertyTypes] = useState<PropertyType[]>([]);
  const [availabilities, setAvailabilities] = useState<Availability[]>([]);
  const [loadingOptions, setLoadingOptions] = useState(true);

  // Collapsible sections state
  const [expandedSections, setExpandedSections] = useState({
    basic: true,
    type: true,
    price: true,
    specs: false,
    features: false,
    sort: false,
  });

  // Animation values for collapsible sections
  const animatedHeights = useRef(
    (Object.keys(expandedSections) as (keyof typeof expandedSections)[]).reduce((acc, key) => {
      acc[key] = new Animated.Value(expandedSections[key] ? 1 : 0);
      return acc;
    }, {} as Record<keyof typeof expandedSections, Animated.Value>)
  ).current;

  // Fetch filter options from API
  useEffect(() => {
    const fetchFilterOptions = async () => {
      try {
        const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.FILTER_OPTIONS}`, {
          headers: {
            'ngrok-skip-browser-warning': 'true',
          },
        });
        if (response.ok) {
          const data = await response.json();
          setPropertyTypes(data.property_types || []);
          setAvailabilities(data.availabilities || []);
        }
      } catch (error) {
        console.error('Failed to fetch filter options:', error);
        // Fallback options
        setPropertyTypes([
          { id: 1, name: 'House' },
          { id: 2, name: 'Apartment' },
          { id: 3, name: 'Condo' },
          { id: 4, name: 'Townhouse' },
          { id: 5, name: 'Villa' },
          { id: 6, name: 'Land' },
          { id: 7, name: 'Commercial' },
        ]);
        setAvailabilities([
          { id: 1, name: 'For Sale', code: 'sale' },
          { id: 2, name: 'For Rent', code: 'rent' },
          { id: 3, name: 'Sold', code: 'sold' },
          { id: 4, name: 'Rented', code: 'rented' },
        ]);
      } finally {
        setLoadingOptions(false);
      }
    };

    if (visible) {
      fetchFilterOptions();
    }
  }, [visible]);

  // Update filters when initialFilters change
  useEffect(() => {
    setFilters(prev => ({ ...prev, ...initialFilters }));
  }, [initialFilters]);

  const toggleSection = (section: keyof typeof expandedSections) => {
    const isExpanded = !expandedSections[section];
    setExpandedSections(prev => ({ ...prev, [section]: isExpanded }));
    
    Animated.timing(animatedHeights[section], {
      toValue: isExpanded ? 1 : 0,
      duration: 300,
      useNativeDriver: false,
    }).start();
  };

  const updateFilter = (key: keyof FilterState, value: any) => {
    setFilters(prev => ({ ...prev, [key]: value }));
  };

  const togglePropertyType = (typeId: number) => {
    setFilters(prev => ({
      ...prev,
      property_types: prev.property_types.includes(typeId)
        ? prev.property_types.filter(id => id !== typeId)
        : [...prev.property_types, typeId],
    }));
  };

  const toggleAvailability = (availabilityId: number) => {
    setFilters(prev => ({
      ...prev,
      availabilities: prev.availabilities.includes(availabilityId)
        ? prev.availabilities.filter(id => id !== availabilityId)
        : [...prev.availabilities, availabilityId],
    }));
  };

  const handleReset = () => {
    const resetFilters: FilterState = {
      keywords: '',
      property_types: [],
      availabilities: [],
      min_sale_price: '',
      max_sale_price: '',
      min_rent_price: '',
      max_rent_price: '',
      bedrooms: '',
      bathrooms: '',
      square_meters: '',
      minimum_lease_months: '',
      furnished: false,
      pet_friendly: false,
      is_featured: false,
      sort: '-created_at',
    };
    setFilters(resetFilters);
    onReset();
  };

  const handleApply = () => {
    // Clean up empty values
    const cleanedFilters: Partial<FilterState> = {};
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) {
        if (Array.isArray(value) && value.length === 0) {
          return;
        }
        cleanedFilters[key as keyof FilterState] = value;
      }
    });
    onApply(cleanedFilters);
    onClose();
  };

  const renderSectionHeader = (title: string, section: keyof typeof expandedSections) => (
    <TouchableOpacity
      style={[styles.sectionHeader, { borderBottomColor: colors.border }]}
      onPress={() => toggleSection(section)}
    >
      <Text style={[styles.sectionTitle, { color: colors.text }]}>{title}</Text>
      <Ionicons
        name={expandedSections[section] ? 'chevron-up' : 'chevron-down'}
        size={20}
        color={colors.textSecondary}
      />
    </TouchableOpacity>
  );

  const renderCollapsibleContent = (section: keyof typeof expandedSections, content: React.ReactNode) => {
    const height = animatedHeights[section].interpolate({
      inputRange: [0, 1],
      outputRange: [0, 450], // Large enough to accommodate content
    });

    return (
      <Animated.View style={[styles.collapsibleContent, { height, overflow: 'hidden' }]}>
        <View style={styles.contentWrapper}>{content}</View>
      </Animated.View>
    );
  };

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
          <TouchableOpacity onPress={onClose} style={styles.headerButton}>
            <Text style={[styles.headerButtonText, { color: colors.textSecondary }]}>Cancel</Text>
          </TouchableOpacity>
          <Text style={[styles.headerTitle, { color: colors.text }]}>Filters</Text>
          <TouchableOpacity onPress={handleReset} style={styles.headerButton}>
            <Text style={[styles.headerButtonText, { color: colors.tint }]}>Reset</Text>
          </TouchableOpacity>
        </View>

        {/* Content */}
        <ScrollView style={styles.scrollView} showsVerticalScrollIndicator={false}>
          {loadingOptions ? (
            <View style={styles.loadingContainer}>
              <ActivityIndicator size="large" color={colors.tint} />
            </View>
          ) : (
            <>
              {/* Basic Search */}
              {renderSectionHeader('Basic Search', 'basic')}
              {renderCollapsibleContent('basic', (
                <View style={styles.sectionContent}>
                  <TextInput
                    style={[styles.textInput, { 
                      backgroundColor: colors.card, 
                      borderColor: colors.border,
                      color: colors.text 
                    }]}
                    placeholder="Keywords, location, address..."
                    placeholderTextColor={colors.textSecondary}
                    value={filters.keywords}
                    onChangeText={(value) => updateFilter('keywords', value)}
                  />
                </View>
              ))}

              {/* Property Type & Availability */}
              {renderSectionHeader('Property Type & Availability', 'type')}
              {renderCollapsibleContent('type', (
                <View style={styles.sectionContent}>
                  <Text style={[styles.label, { color: colors.text }]}>Property Type</Text>
                  <View style={styles.chipContainer}>
                    {propertyTypes.map(type => (
                      <TouchableOpacity
                        key={type.id}
                        style={[
                          styles.chip,
                          {
                            backgroundColor: filters.property_types.includes(type.id)
                              ? colors.tint
                              : colors.card,
                            borderColor: colors.border,
                          },
                        ]}
                        onPress={() => togglePropertyType(type.id)}
                      >
                        <Text
                          style={[
                            styles.chipText,
                            {
                              color: filters.property_types.includes(type.id)
                                ? '#fff'
                                : colors.text,
                            },
                          ]}
                        >
                          {type.name}
                        </Text>
                      </TouchableOpacity>
                    ))}
                  </View>

                  <Text style={[styles.label, { color: colors.text, marginTop: 16 }]}>Availability</Text>
                  <View style={styles.chipContainer}>
                    {availabilities.map(availability => (
                      <TouchableOpacity
                        key={availability.id}
                        style={[
                          styles.chip,
                          {
                            backgroundColor: filters.availabilities.includes(availability.id)
                              ? colors.tint
                              : colors.card,
                            borderColor: colors.border,
                          },
                        ]}
                        onPress={() => toggleAvailability(availability.id)}
                      >
                        <Text
                          style={[
                            styles.chipText,
                            {
                              color: filters.availabilities.includes(availability.id)
                                ? '#fff'
                                : colors.text,
                            },
                          ]}
                        >
                          {availability.name}
                        </Text>
                      </TouchableOpacity>
                    ))}
                  </View>
                </View>
              ))}

              {/* Price Range */}
              {renderSectionHeader('Price Range', 'price')}
              {renderCollapsibleContent('price', (
                <View style={styles.sectionContent}>
                  <Text style={[styles.label, { color: colors.text }]}>Sale Price Range</Text>
                  <View style={styles.row}>
                    <TextInput
                      style={[styles.halfInput, { 
                        backgroundColor: colors.card, 
                        borderColor: colors.border,
                        color: colors.text 
                      }]}
                      placeholder="Min"
                      placeholderTextColor={colors.textSecondary}
                      value={filters.min_sale_price}
                      onChangeText={(value) => updateFilter('min_sale_price', value)}
                      keyboardType="numeric"
                    />
                    <TextInput
                      style={[styles.halfInput, { 
                        backgroundColor: colors.card, 
                        borderColor: colors.border,
                        color: colors.text 
                      }]}
                      placeholder="Max"
                      placeholderTextColor={colors.textSecondary}
                      value={filters.max_sale_price}
                      onChangeText={(value) => updateFilter('max_sale_price', value)}
                      keyboardType="numeric"
                    />
                  </View>

                  <Text style={[styles.label, { color: colors.text, marginTop: 16 }]}>Rent Price Range</Text>
                  <View style={styles.row}>
                    <TextInput
                      style={[styles.halfInput, { 
                        backgroundColor: colors.card, 
                        borderColor: colors.border,
                        color: colors.text 
                      }]}
                      placeholder="Min"
                      placeholderTextColor={colors.textSecondary}
                      value={filters.min_rent_price}
                      onChangeText={(value) => updateFilter('min_rent_price', value)}
                      keyboardType="numeric"
                    />
                    <TextInput
                      style={[styles.halfInput, { 
                        backgroundColor: colors.card, 
                        borderColor: colors.border,
                        color: colors.text 
                      }]}
                      placeholder="Max"
                      placeholderTextColor={colors.textSecondary}
                      value={filters.max_rent_price}
                      onChangeText={(value) => updateFilter('max_rent_price', value)}
                      keyboardType="numeric"
                    />
                  </View>
                </View>
              ))}

              {/* Property Specifications */}
              {renderSectionHeader('Property Specifications', 'specs')}
              {renderCollapsibleContent('specs', (
                <View style={styles.sectionContent}>
                  <Text style={[styles.label, { color: colors.text }]}>Bedrooms</Text>
                  <View style={styles.chipContainer}>
                    {BEDROOM_OPTIONS.map(option => (
                      <TouchableOpacity
                        key={option}
                        style={[
                          styles.chip,
                          {
                            backgroundColor: filters.bedrooms === option
                              ? colors.tint
                              : colors.card,
                            borderColor: colors.border,
                          },
                        ]}
                        onPress={() => updateFilter('bedrooms', option === 'Any' ? '' : option)}
                      >
                        <Text
                          style={[
                            styles.chipText,
                            {
                              color: filters.bedrooms === option
                                ? '#fff'
                                : colors.text,
                            },
                          ]}
                        >
                          {option}
                        </Text>
                      </TouchableOpacity>
                    ))}
                  </View>

                  <Text style={[styles.label, { color: colors.text, marginTop: 16 }]}>Bathrooms</Text>
                  <View style={styles.chipContainer}>
                    {BATHROOM_OPTIONS.map(option => (
                      <TouchableOpacity
                        key={option}
                        style={[
                          styles.chip,
                          {
                            backgroundColor: filters.bathrooms === option
                              ? colors.tint
                              : colors.card,
                            borderColor: colors.border,
                          },
                        ]}
                        onPress={() => updateFilter('bathrooms', option === 'Any' ? '' : option)}
                      >
                        <Text
                          style={[
                            styles.chipText,
                            {
                              color: filters.bathrooms === option
                                ? '#fff'
                                : colors.text,
                            },
                          ]}
                        >
                          {option}
                        </Text>
                      </TouchableOpacity>
                    ))}
                  </View>

                  <View style={styles.row}>
                    <View style={styles.halfContainer}>
                      <Text style={[styles.label, { color: colors.text }]}>Square Meters</Text>
                      <TextInput
                        style={[styles.fullInput, { 
                          backgroundColor: colors.card, 
                          borderColor: colors.border,
                          color: colors.text 
                        }]}
                        placeholder="Min area"
                        placeholderTextColor={colors.textSecondary}
                        value={filters.square_meters}
                        onChangeText={(value) => updateFilter('square_meters', value)}
                        keyboardType="numeric"
                      />
                    </View>
                  </View>

                  <View style={styles.row}>
                    <View style={styles.halfContainer}>
                      <Text style={[styles.label, { color: colors.text }]}>Min Lease (months)</Text>
                      <TextInput
                        style={[styles.fullInput, { 
                          backgroundColor: colors.card, 
                          borderColor: colors.border,
                          color: colors.text 
                        }]}
                        placeholder="For rentals"
                        placeholderTextColor={colors.textSecondary}
                        value={filters.minimum_lease_months}
                        onChangeText={(value) => updateFilter('minimum_lease_months', value)}
                        keyboardType="numeric"
                      />
                    </View>
                  </View>
                </View>
              ))}

              {/* Features */}
              {renderSectionHeader('Features & Amenities', 'features')}
              {renderCollapsibleContent('features', (
                <View style={styles.sectionContent}>
                  {[
                    { key: 'furnished', label: 'Furnished' },
                    { key: 'pet_friendly', label: 'Pet Friendly' },
                    { key: 'is_featured', label: 'Featured Only' },
                  ].map(({ key, label }) => (
                    <TouchableOpacity
                      key={key}
                      style={styles.switchRow}
                      onPress={() => updateFilter(key as keyof FilterState, !filters[key as keyof FilterState])}
                    >
                      <Text style={[styles.switchLabel, { color: colors.text }]}>{label}</Text>
                      <View
                        style={[
                          styles.switch,
                          {
                            backgroundColor: filters[key as keyof FilterState]
                              ? colors.tint
                              : colors.border,
                          },
                        ]}
                      >
                        <View
                          style={[
                            styles.switchThumb,
                            {
                              backgroundColor: '#fff',
                              transform: [
                                {
                                  translateX: filters[key as keyof FilterState] ? 20 : 2,
                                },
                              ],
                            },
                          ]}
                        />
                      </View>
                    </TouchableOpacity>
                  ))}
                </View>
              ))}

              {/* Sort By */}
              {renderSectionHeader('Sort By', 'sort')}
              {renderCollapsibleContent('sort', (
                <View style={styles.sectionContent}>
                  {SORT_OPTIONS.map(option => (
                    <TouchableOpacity
                      key={option.value}
                      style={styles.optionRow}
                      onPress={() => updateFilter('sort', option.value)}
                    >
                      <Text style={[styles.optionLabel, { color: colors.text }]}>{option.label}</Text>
                      {filters.sort === option.value && (
                        <Ionicons name="checkmark" size={20} color={colors.tint} />
                      )}
                    </TouchableOpacity>
                  ))}
                </View>
              ))}
            </>
          )}
        </ScrollView>

        {/* Footer */}
        <View style={[styles.footer, { borderTopColor: colors.border }]}>
          <TouchableOpacity
            style={[styles.applyButton, { backgroundColor: colors.tint }]}
            onPress={handleApply}
            disabled={loading}
          >
            {loading ? (
              <ActivityIndicator size="small" color="#fff" />
            ) : (
              <Text style={styles.applyButtonText}>Apply Filters</Text>
            )}
          </TouchableOpacity>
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
  headerButton: {
    paddingVertical: 4,
    paddingHorizontal: 8,
  },
  headerButtonText: {
    fontSize: 16,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: '600',
  },
  scrollView: {
    flex: 1,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: 100,
  },
  sectionHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderBottomWidth: 1,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: '600',
  },
  collapsibleContent: {
    overflow: 'hidden',
  },
  contentWrapper: {
    paddingHorizontal: 16,
    paddingBottom: 12,
  },
  sectionContent: {
    paddingTop: 12,
  },
  textInput: {
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 16,
  },
  label: {
    fontSize: 14,
    fontWeight: '500',
    marginBottom: 8,
  },
  chipContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  chip: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
    borderWidth: 1,
  },
  chipText: {
    fontSize: 14,
    fontWeight: '500',
  },
  row: {
    flexDirection: 'row',
    gap: 12,
  },
  halfInput: {
    flex: 1,
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 16,
  },
  halfContainer: {
    flex: 1,
  },
  fullInput: {
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 16,
  },
  switchRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 12,
  },
  switchLabel: {
    fontSize: 16,
  },
  switch: {
    width: 44,
    height: 26,
    borderRadius: 13,
    padding: 2,
  },
  switchThumb: {
    width: 22,
    height: 22,
    borderRadius: 11,
  },
  optionRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 12,
  },
  optionLabel: {
    fontSize: 16,
  },
  footer: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
  },
  applyButton: {
    paddingVertical: 14,
    borderRadius: 8,
    alignItems: 'center',
  },
  applyButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
});
