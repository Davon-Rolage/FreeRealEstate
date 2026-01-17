import React from 'react';
import {ScrollView, StyleSheet, View} from 'react-native';
import {SafeAreaView} from 'react-native-safe-area-context';
import {Stack} from 'expo-router';
import {useThemeColors} from '@/hooks/useThemeColors';
import {ThemedText} from '@/components/themed-text';
import {useTheme} from '@/contexts/ThemeContext';
import {useEffect, useState} from 'react';

export default function TermsOfServiceScreen() {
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
          title: 'Terms of Service',
          headerStyle: {backgroundColor: colors.card},
          headerTintColor: colors.text,
          headerBackTitle: 'Back',
        }}
      />
      <ScrollView style={styles.scrollView} contentContainerStyle={styles.content}>
        <ThemedText type="title" style={styles.title}>Terms of Service</ThemedText>
        <ThemedText style={[styles.lastUpdated, {color: colors.textSecondary}]}>
          Last updated: January 2026
        </ThemedText>

        <Section title="1. Acceptance of Terms" colors={colors}>
          <ThemedText style={styles.paragraph}>
            By accessing or using FreeRealEstate Property 99 ("the Platform"), you agree to be bound by these Terms of Service ("Terms"). If you do not agree to these Terms, please do not use our services.
          </ThemedText>
          <ThemedText style={styles.paragraph}>
            We reserve the right to modify these Terms at any time. Your continued use of the Platform after any changes constitutes acceptance of the new Terms.
          </ThemedText>
        </Section>

        <Section title="2. Description of Service" colors={colors}>
          <ThemedText style={styles.paragraph}>
            FreeRealEstate Property 99 is an online real estate platform that connects property buyers, sellers, renters, and real estate agents. Our services include:
          </ThemedText>
          <BulletList items={[
            'Property listing and search functionality',
            'Agent profiles and verification',
            'Messaging between users',
            'Property comparison tools',
            'Saved searches and favorites',
          ]} colors={colors} />
        </Section>

        <Section title="3. User Accounts" colors={colors}>
          <ThemedText style={styles.subheading}>Registration</ThemedText>
          <ThemedText style={styles.paragraph}>
            To access certain features, you must create an account. You agree to:
          </ThemedText>
          <BulletList items={[
            'Provide accurate and complete information',
            'Maintain the security of your account credentials',
            'Notify us immediately of any unauthorized access',
            'Be responsible for all activities under your account',
          ]} colors={colors} />
          
          <ThemedText style={styles.subheading}>Account Types</ThemedText>
          <BulletList items={[
            'Regular Users: Can browse listings, save favorites, and contact agents',
            'Agents: Can list properties and must complete verification process',
          ]} colors={colors} />
        </Section>

        <Section title="4. Property Listings" colors={colors}>
          <ThemedText style={styles.subheading}>Listing Requirements</ThemedText>
          <ThemedText style={styles.paragraph}>
            When creating property listings, you agree to:
          </ThemedText>
          <BulletList items={[
            'Provide accurate and truthful information about the property',
            'Only list properties you have the right to sell or rent',
            'Keep listing information up-to-date',
            'Use appropriate and non-misleading photos',
            'Comply with all applicable real estate laws and regulations',
          ]} colors={colors} />
          
          <ThemedText style={styles.subheading}>Prohibited Content</ThemedText>
          <ThemedText style={styles.paragraph}>Listings must not contain:</ThemedText>
          <BulletList items={[
            'False or misleading information',
            'Discriminatory language or practices',
            'Illegal properties or activities',
            'Spam or duplicate listings',
          ]} colors={colors} />
        </Section>

        <Section title="5. Agent Verification" colors={colors}>
          <ThemedText style={styles.paragraph}>
            Real estate agents must complete our verification process before their listings become publicly visible. This process includes:
          </ThemedText>
          <BulletList items={[
            'Submission of valid identification documents',
            'Proof of real estate license (where applicable)',
            'Review by our verification team',
          ]} colors={colors} />
        </Section>

        <Section title="6. User Conduct" colors={colors}>
          <ThemedText style={styles.paragraph}>You agree not to:</ThemedText>
          <BulletList items={[
            'Violate any applicable laws or regulations',
            'Harass, abuse, or harm other users',
            'Impersonate any person or entity',
            'Use the Platform for fraudulent purposes',
            'Attempt to gain unauthorized access to our systems',
            'Interfere with the proper functioning of the Platform',
          ]} colors={colors} />
        </Section>

        <Section title="7. Intellectual Property" colors={colors}>
          <ThemedText style={styles.paragraph}>
            The Platform and its original content, features, and functionality are owned by FreeRealEstate Property 99 and are protected by international copyright, trademark, and other intellectual property laws.
          </ThemedText>
        </Section>

        <Section title="8. Disclaimer of Warranties" colors={colors}>
          <ThemedText style={styles.paragraph}>
            THE PLATFORM IS PROVIDED "AS IS" AND "AS AVAILABLE" WITHOUT WARRANTIES OF ANY KIND. WE DO NOT GUARANTEE:
          </ThemedText>
          <BulletList items={[
            'The accuracy or completeness of property listings',
            'The reliability or availability of the Platform',
            'That the Platform will meet your requirements',
          ]} colors={colors} />
        </Section>

        <Section title="9. Limitation of Liability" colors={colors}>
          <ThemedText style={styles.paragraph}>
            TO THE MAXIMUM EXTENT PERMITTED BY LAW, FREEREALESTATE PROPERTY 99 SHALL NOT BE LIABLE FOR ANY INDIRECT, INCIDENTAL, SPECIAL, CONSEQUENTIAL, OR PUNITIVE DAMAGES ARISING FROM YOUR USE OF THE PLATFORM.
          </ThemedText>
        </Section>

        <Section title="10. Termination" colors={colors}>
          <ThemedText style={styles.paragraph}>
            We may terminate or suspend your account and access to the Platform at any time, without prior notice, for conduct that we believe violates these Terms or is harmful to other users.
          </ThemedText>
        </Section>

        <Section title="11. Governing Law" colors={colors}>
          <ThemedText style={styles.paragraph}>
            These Terms shall be governed by and construed in accordance with the laws of Thailand, without regard to its conflict of law provisions.
          </ThemedText>
        </Section>

        {/* TODO: Add contact us */}
        {/* <Section title="12. Contact Information" colors={colors}>
          <ThemedText style={styles.paragraph}>
            For questions about these Terms, please contact us at:
          </ThemedText>
          <View style={[styles.contactCard, {backgroundColor: colors.card, borderColor: colors.border}]}>
            <ThemedText style={styles.contactText}>FreeRealEstate Property 99</ThemedText>
            <ThemedText style={[styles.contactText, {color: colors.textSecondary}]}>
              legal@freerealestate.com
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
