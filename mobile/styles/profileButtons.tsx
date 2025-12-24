import {StyleSheet} from 'react-native';

export const profileButtonStyles = StyleSheet.create({
  // Base button style
  button: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    borderRadius: 8,
    borderWidth: 1,
    marginTop: 10,
    marginBottom: 10,
  },
  
  // Icon styling
  icon: {
    marginRight: 12,
  },
  
  // Content wrapper
  buttonContent: {
    flex: 1,
    marginLeft: 12,
  },
  
  // Button title
  buttonText: {
    fontSize: 16,
    fontWeight: '600',
  },
  
  // Button subtitle
  buttonSubtext: {
    fontSize: 14,
    fontStyle: 'italic',
  },
  
  // Chevron icon
  chevron: {
    marginLeft: 12,
  },
});
