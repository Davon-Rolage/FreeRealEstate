import React from 'react';
import {ScrollView, StyleSheet, View} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {Stack} from 'expo-router';
import {useThemeColors} from '@/hooks/useThemeColors';
import {ThemedText} from '@/components/themed-text';
import {useTheme} from '@/contexts/ThemeContext';
import {useEffect, useState} from 'react';
import {BRAND_NAME} from '@/config/constants';

export default function PrivacyPolicyScreen() {
  const colors = useThemeColors();
  const {colorScheme} = useTheme();
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    setIsReady(true);
  }, [colorScheme]);

  if (!isReady) {
    return null;
  }

  return (
    <SafeAreaView style={[styles.container, {backgroundColor: colors.background}]} edges={['top', 'bottom']}>
      <Stack.Screen
        options={{
          title: 'Privacy Policy',
          headerStyle: {backgroundColor: colors.card},
          headerTintColor: colors.text,
          headerBackTitle: 'Back',
        }}
      />
      <ScrollView style={styles.scrollView} contentContainerStyle={styles.content}>
        <ThemedText type="title" style={styles.title}>Privacy Policy</ThemedText>
        <ThemedText style={[styles.lastUpdated, {color: colors.textSecondary}]}>
          Last updated: January 2026
        </ThemedText>

        <Section title="1. Introduction" colors={colors}>
          <ThemedText style={styles.paragraph}>
            Welcome to {BRAND_NAME} ("we," "our," or "us"). We are committed to protecting your personal information and your right to privacy. This Privacy Policy explains how we collect, use, disclose, and safeguard your information when you use our mobile application and services.
          </ThemedText>
        </Section>

        <Section title="2. Information We Collect" colors={colors}>
          <ThemedText style={styles.subheading}>Personal Information</ThemedText>
          <ThemedText style={styles.paragraph}>
            We may collect personal information that you voluntarily provide to us when you:
          </ThemedText>
          <BulletList items={[
            'Register for an account',
            'List a property',
            'Contact us or other users',
            'Use our mobile application',
          ]} colors={colors} />
          
          <ThemedText style={styles.paragraph}>This information may include:</ThemedText>
          <BulletList items={[
            'Name and contact information (email, phone number)',
            'Account credentials (username, password)',
            'Profile information (photo, bio)',
            'Property listing details',
            'Device information and location data',
          ]} colors={colors} />
        </Section>

        <Section title="3. How We Use Your Information" colors={colors}>
          <ThemedText style={styles.paragraph}>We use the information we collect to:</ThemedText>
          <BulletList items={[
            'Provide, operate, and maintain our services',
            'Process and manage your account registration',
            'Facilitate property listings and searches',
            'Enable communication between users',
            'Send administrative information and updates',
            'Personalize your experience',
            'Analyze usage patterns to improve our services',
            'Detect and prevent fraud and security threats',
          ]} colors={colors} />
        </Section>

        <Section title="4. Information Sharing" colors={colors}>
          <ThemedText style={styles.paragraph}>
            We may share your information in the following situations:
          </ThemedText>
          <BulletList items={[
            'With Other Users: Property listings and agent profiles are visible to other users',
            'Service Providers: Third-party vendors who perform services on our behalf',
            'Legal Requirements: When required by law or to protect our rights',
            'Business Transfers: In connection with a merger, acquisition, or sale',
            'With Your Consent: For any other purpose with your consent',
          ]} colors={colors} />
        </Section>

        <Section title="5. Data Security" colors={colors}>
          <ThemedText style={styles.paragraph}>
            We implement appropriate technical and organizational security measures to protect your personal information. However, no method of transmission over the Internet or electronic storage is 100% secure, and we cannot guarantee absolute security.
          </ThemedText>
        </Section>

        <Section title="6. Your Rights" colors={colors}>
          <ThemedText style={styles.paragraph}>
            Depending on your location, you may have the following rights:
          </ThemedText>
          <BulletList items={[
            'Access and receive a copy of your personal data',
            'Rectify inaccurate personal data',
            'Request deletion of your personal data',
            'Object to or restrict processing of your data',
            'Data portability',
            'Withdraw consent at any time',
          ]} colors={colors} />
        </Section>

        <Section title="7. Children\'s Privacy" colors={colors}>
          <ThemedText style={styles.paragraph}>
            Our services are not intended for individuals under the age of 18. We do not knowingly collect personal information from children.
          </ThemedText>
        </Section>

        <Section title="8. Changes to This Policy" colors={colors}>
          <ThemedText style={styles.paragraph}>
            We may update this privacy policy from time to time. The updated version will be indicated by an updated "Last updated" date. We encourage you to review this privacy policy periodically.
          </ThemedText>
        </Section>

        {/* TODO: Add contact us */}
        {/* <Section title="9. Contact Us" colors={colors}>
          <ThemedText style={styles.paragraph}>
            If you have questions or concerns about this privacy policy, please contact us at:
          </ThemedText>
          <View style={[styles.contactCard, {backgroundColor: colors.card, borderColor: colors.border}]}>
            <ThemedText style={styles.contactText}>{BRAND_NAME}</ThemedText>
            <ThemedText style={[styles.contactText, {color: colors.textSecondary}]}>
              privacy@peeraphatproperty99.com
            </ThemedText>
            <ThemedText style={[styles.contactText, {color: colors.textSecondary}]}>
              Phuket, Thailand
            </ThemedText>
          </View>
        </Section> */}

      </ScrollView>
    </SafeAreaView>
  );
}

interface SectionProps {
  title: string;
  children: React.ReactNode;
  colors: any;
}

function Section({title, children, colors}: SectionProps) {
  return (
    <View style={styles.section}>
      <ThemedText style={[styles.sectionTitle, {color: colors.tint}]}>{title}</ThemedText>
      {children}
    </View>
  );
}

interface BulletListProps {
  items: string[];
  colors: any;
}

function BulletList({items, colors}: BulletListProps) {
  return (
    <View style={styles.bulletList}>
      {items.map((item, index) => (
        <View key={index} style={styles.bulletItem}>
          <ThemedText style={[styles.bullet, {color: colors.tint}]}>•</ThemedText>
          <ThemedText style={styles.bulletText}>{item}</ThemedText>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  scrollView: {
    flex: 1,
  },
  content: {
    padding: 20,
    paddingBottom: 40,
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    textAlign: 'center',
    marginBottom: 8,
  },
  lastUpdated: {
    textAlign: 'center',
    marginBottom: 24,
    fontSize: 14,
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    marginBottom: 12,
  },
  subheading: {
    fontSize: 16,
    fontWeight: '600',
    marginBottom: 8,
    marginTop: 8,
  },
  paragraph: {
    fontSize: 15,
    lineHeight: 22,
    marginBottom: 12,
  },
  bulletList: {
    marginLeft: 8,
    marginBottom: 12,
  },
  bulletItem: {
    flexDirection: 'row',
    marginBottom: 6,
  },
  bullet: {
    fontSize: 15,
    marginRight: 8,
    fontWeight: 'bold',
  },
  bulletText: {
    fontSize: 15,
    lineHeight: 22,
    flex: 1,
  },
  contactCard: {
    padding: 16,
    borderRadius: 8,
    borderWidth: 1,
    marginTop: 8,
  },
  contactText: {
    fontSize: 15,
    marginBottom: 4,
  },
});
