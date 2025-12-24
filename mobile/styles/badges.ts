import {StyleSheet} from 'react-native';

export const badgeStyles = StyleSheet.create({
  badges: {
    flexDirection: 'column',
    gap: 8,
    alignItems: 'flex-end',
  },
    badge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
    gap: 6,
  },
    badgeText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: 'bold',
  },
    availabilityBadge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
  },
  availabilityText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: 'bold',
  },
  featuredBadge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
    backgroundColor: '#ffc107',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  featuredStar: {
    marginTop: -1,
  },
  featuredText: {
    color: '#000',
    fontSize: 12,
    fontWeight: 'bold',
  },
});
