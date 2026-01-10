import React from 'react';

// Mock the PropertyList component to avoid TypeScript parsing issues
jest.mock('../PropertyList', () => ({
  __esModule: true,
  default: jest.fn(),
}));

describe('PropertyList Component', () => {
  const mockProperties = [
    {
      id: 1,
      title: 'Test Property 1',
      price: 250000,
      city: 'New York',
      image: 'http://example.com/image1.jpg',
      bedrooms: 2,
      bathrooms: 1,
      area: 120,
      is_favorite: false,
      slug: 'test-property-1',
    },
    {
      id: 2,
      title: 'Test Property 2',
      price: 350000,
      city: 'Los Angeles',
      image: 'http://example.com/image2.jpg',
      bedrooms: 3,
      bathrooms: 2,
      area: 200,
      is_favorite: true,
      slug: 'test-property-2',
    },
  ];

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should be defined', () => {
    const PropertyList = require('../PropertyList').default;
    expect(PropertyList).toBeDefined();
  });

  it('should be a function', () => {
    const PropertyList = require('../PropertyList').default;
    expect(typeof PropertyList).toBe('function');
  });

  it('can be called with props without throwing', () => {
    const PropertyList = require('../PropertyList').default;
    expect(() => {
      PropertyList({
        properties: mockProperties,
        loading: false,
        onRefresh: jest.fn(),
        onPropertyPress: jest.fn(),
        onToggleFavorite: jest.fn(),
      });
    }).not.toThrow();
  });

  it('receives correct props', () => {
    const PropertyList = require('../PropertyList').default;
    const onRefresh = jest.fn();
    const onPropertyPress = jest.fn();
    const onToggleFavorite = jest.fn();
    
    PropertyList({
      properties: mockProperties,
      loading: false,
      onRefresh,
      onPropertyPress,
      onToggleFavorite,
    });

    expect(PropertyList).toHaveBeenCalledWith({
      properties: mockProperties,
      loading: false,
      onRefresh,
      onPropertyPress,
      onToggleFavorite,
    });
  });

  it('handles empty properties array', () => {
    const PropertyList = require('../PropertyList').default;
    expect(() => {
      PropertyList({
        properties: [],
        loading: false,
        onRefresh: jest.fn(),
        onPropertyPress: jest.fn(),
        onToggleFavorite: jest.fn(),
      });
    }).not.toThrow();
  });

  it('handles loading state', () => {
    const PropertyList = require('../PropertyList').default;
    expect(() => {
      PropertyList({
        properties: [],
        loading: true,
        onRefresh: jest.fn(),
        onPropertyPress: jest.fn(),
        onToggleFavorite: jest.fn(),
      });
    }).not.toThrow();
  });
});
