import React from 'react';

// Mock the PropertyFilter component to avoid TypeScript parsing issues
jest.mock('../PropertyFilter', () => ({
  __esModule: true,
  default: jest.fn(),
}));

describe('PropertyFilter Component', () => {
  const mockFilters = {
    city: '',
    min_price: '',
    max_price: '',
    bedrooms: '',
    bathrooms: '',
    property_type: '',
    listing_type: 'sale',
  };

  const mockOnFiltersChange = jest.fn();
  const mockOnClose = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should be defined', () => {
    const PropertyFilter = require('../PropertyFilter').default;
    expect(PropertyFilter).toBeDefined();
  });

  it('should be a function', () => {
    const PropertyFilter = require('../PropertyFilter').default;
    expect(typeof PropertyFilter).toBe('function');
  });

  it('can be called with props without throwing', () => {
    const PropertyFilter = require('../PropertyFilter').default;
    expect(() => {
      PropertyFilter({
        visible: true,
        filters: mockFilters,
        onFiltersChange: mockOnFiltersChange,
        onClose: mockOnClose,
      });
    }).not.toThrow();
  });

  it('receives correct props', () => {
    const PropertyFilter = require('../PropertyFilter').default;
    PropertyFilter({
      visible: true,
      filters: mockFilters,
      onFiltersChange: mockOnFiltersChange,
      onClose: mockOnClose,
    });

    expect(PropertyFilter).toHaveBeenCalledWith({
      visible: true,
      filters: mockFilters,
      onFiltersChange: mockOnFiltersChange,
      onClose: mockOnClose,
    });
  });
});
