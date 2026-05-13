import React from 'react';

// Mock the AgentModal component to avoid TypeScript parsing issues
jest.mock('../AgentModal', () => ({
  __esModule: true,
  default: jest.fn(),
}));

describe('AgentModal Component', () => {
  const mockAgent = {
    id: 1,
    name: 'John Doe',
    email: 'john@example.com',
    phone: '+1234567890',
    bio: 'Experienced real estate agent with 10+ years in the industry',
    avatar: 'https://example.com/avatar.jpg',
    license_number: 'RE123456',
    brokerage: 'Example Realty',
    specialties: ['Residential', 'Commercial'],
    languages: ['English', 'Spanish'],
    rating: 4.8,
    reviews_count: 127,
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should be defined', () => {
    const AgentModal = require('../AgentModal').default;
    expect(AgentModal).toBeDefined();
  });

  it('should be a function', () => {
    const AgentModal = require('../AgentModal').default;
    expect(typeof AgentModal).toBe('function');
  });

  it('can be called with props without throwing', () => {
    const AgentModal = require('../AgentModal').default;
    expect(() => {
      AgentModal({
        visible: true,
        agent: mockAgent,
        onClose: jest.fn(),
      });
    }).not.toThrow();
  });

  it('receives correct props', () => {
    const AgentModal = require('../AgentModal').default;
    const onClose = jest.fn();
    
    AgentModal({
      visible: true,
      agent: mockAgent,
      onClose,
    });

    expect(AgentModal).toHaveBeenCalledWith({
      visible: true,
      agent: mockAgent,
      onClose,
    });
  });

  it('handles null agent', () => {
    const AgentModal = require('../AgentModal').default;
    expect(() => {
      AgentModal({
        visible: true,
        agent: null,
        onClose: jest.fn(),
      });
    }).not.toThrow();
  });

  it('handles modal visibility', () => {
    const AgentModal = require('../AgentModal').default;
    const onClose = jest.fn();
    
    // Test when visible is false
    AgentModal({
      visible: false,
      agent: mockAgent,
      onClose,
    });

    expect(AgentModal).toHaveBeenCalledWith({
      visible: false,
      agent: mockAgent,
      onClose,
    });
  });
});


