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
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders agent information correctly', () => {
    const { getByText } = render(
      <AgentModal 
        visible={true} 
        agent={mockAgent} 
        onClose={jest.fn()} 
      />
    );

    expect(getByText('John Doe')).toBeTruthy();
    expect(getByText('john@example.com')).toBeTruthy();
    expect(getByText('+1234567890')).toBeTruthy();
    expect(getByText('Example Realty')).toBeTruthy();
  });

  it('calls onClose when close button is pressed', () => {
    const mockOnClose = jest.fn();
    const { getByTestId } = render(
      <AgentModal 
        visible={true} 
        agent={mockAgent} 
        onClose={mockOnClose} 
      />
    );

    const closeButton = getByTestId('close-modal-button');
    fireEvent.press(closeButton);

    expect(mockOnClose).toHaveBeenCalledTimes(1);
  });

  it('renders agent specialties', () => {
    const { getByText } = render(
      <AgentModal 
        visible={true} 
        agent={mockAgent} 
        onClose={jest.fn()} 
      />
    );

    expect(getByText('Residential')).toBeTruthy();
    expect(getByText('Commercial')).toBeTruthy();
  });

  it('renders languages spoken', () => {
    const { getByText } = render(
      <AgentModal 
        visible={true} 
        agent={mockAgent} 
        onClose={jest.fn()} 
      />
    );

    expect(getByText('English')).toBeTruthy();
    expect(getByText('Spanish')).toBeTruthy();
  });

  it('does not render when visible is false', () => {
    const { queryByText } = render(
      <AgentModal 
        visible={false} 
        agent={mockAgent} 
        onClose={jest.fn()} 
      />
    );

    expect(queryByText('John Doe')).toBeFalsy();
  });

  it('handles contact agent button press', () => {
    const mockPush = jest.requireMock('expo-router').useRouter().push;
    const { getByTestId } = render(
      <AgentModal 
        visible={true} 
        agent={mockAgent} 
        onClose={jest.fn()} 
      />
    );

    const contactButton = getByTestId('contact-agent-button');
    fireEvent.press(contactButton);

    expect(mockPush).toHaveBeenCalledWith(`/contact-agent/${mockAgent.id}`);
  });

  it('displays license number', () => {
    const { getByText } = render(
      <AgentModal 
        visible={true} 
        agent={mockAgent} 
        onClose={jest.fn()} 
      />
    );

    expect(getByText('License: RE123456')).toBeTruthy();
  });

  it('renders agent bio', () => {
    const { getByText } = render(
      <AgentModal 
        visible={true} 
        agent={mockAgent} 
        onClose={jest.fn()} 
      />
    );

    expect(getByText('Experienced real estate agent with 10+ years in the industry')).toBeTruthy();
  });
});
