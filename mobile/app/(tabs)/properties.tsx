import React from 'react';
import {Stack} from 'expo-router';
import PropertyList from '@/components/PropertyList';
import {API_CONFIG} from '@/config/api';
import {useThemeColors} from '@/hooks/useThemeColors';
import {StyleSheet, TouchableOpacity, View} from 'react-native';
import {Ionicons} from '@expo/vector-icons';
import {useAuth} from '@/contexts/AuthContext';

export default function PropertiesScreen() {
  const colors = useThemeColors();
  const { token } = useAuth();

  return (
    <>
      <Stack.Screen
        options={{
          title: 'Properties',
          headerStyle: {
            backgroundColor: colors.background,
          },
          headerTintColor: colors.text,
          headerRight: () => (
            <TouchableOpacity
              style={styles.filterButton}
              onPress={() => {
                // TODO: Implement filters
              }}
            >
              <Ionicons name="filter" size={24} color={colors.tint} />
            </TouchableOpacity>
          ),
        }}
      />
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <PropertyList
          endpoint={`${API_CONFIG.BASE_URL}/properties/api/properties/`}
          authToken={token || undefined}
          emptyMessage="No properties found"
          showAgent={true}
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
  },
});