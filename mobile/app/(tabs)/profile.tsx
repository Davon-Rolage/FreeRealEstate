import React, { useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  Image,
  Modal,
  Platform,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuth } from '../../contexts/AuthContext';
import { useTheme } from '../../contexts/ThemeContext';
import { useThemeColors } from '../../hooks/useThemeColors';
import { useGoogleAuth } from '../../hooks/useGoogleAuth';
import { GoogleSignInButton } from '../../components/GoogleSignInButton';
import { router } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { profileButtonStyles } from '../../styles/profileButtons';
import { API_CONFIG, ensureHttps } from '../../config/api';

export default function ProfileScreen() {
  const { user, userStats, isLoading, login, logout, updateUserStats } = useAuth();
  const { theme, colorScheme, setTheme } = useTheme();
  const colors = useThemeColors();
  const {request: googleRequest, promptAsync: googlePrompt, loading: googleLoading, error: googleError} = useGoogleAuth();
  const [emailOrUsername, setEmailOrUsername] = useState('');
  const [password, setPassword] = useState('');
  const [isLogging, setIsLogging] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showLogoutModal, setShowLogoutModal] = useState(false);

  const onRefresh = async () => {
    setRefreshing(true);
    await updateUserStats();
    setRefreshing(false);
  };

  const handleLogin = async () => {
    if (!emailOrUsername || !password) {
      Alert.alert('Error', 'Please enter email/username and password');
      return;
    }

    setIsLogging(true);
    const result = await login(emailOrUsername, password);
    setIsLogging(false);

    if (!result.success) {
      Alert.alert('Login Failed', result.error || 'An error occurred');
    } else {
      setEmailOrUsername('');
      setPassword('');
    }
  };

  const handleLogout = () => {
    if (Platform.OS === 'web') {
      // Use browser confirm on web
      if (window.confirm('Are you sure you want to logout?')) {
        logout();
      }
    } else {
      // Show modal on mobile
      setShowLogoutModal(true);
    }
  };

  const confirmLogout = () => {
    setShowLogoutModal(false);
    logout();
  };

  if (isLoading) {
    return (
      <View style={[styles.container, { backgroundColor: colors.background }]}>
        <ActivityIndicator size="large" color={colors.tint} />
      </View>
    );
  }

  if (user) {
    // User is logged in
    return (
      <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]} edges={['top']}>
        <ScrollView
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={onRefresh}
              tintColor={colors.tint}
              colors={[colors.tint]}
            />
          }
        >
          <View style={[styles.profileCard, { backgroundColor: colors.card }]}>
            <View style={styles.profileHeader}>
              <View style={styles.avatarContainer}>
                {user.profile_picture ? (
                  <Image source={{ uri: ensureHttps(`${API_CONFIG.BASE_URL}${user.profile_picture}`) }} style={styles.avatar} />
                ) : (
                  <View style={[styles.avatarPlaceholder, { backgroundColor: colors.inputBackground }]}>
                    <Ionicons name="person" size={48} color={colors.textSecondary} />
                  </View>
                )}
              </View>
            </View>

            <View style={styles.infoRow}>
              <Text style={[styles.label, { color: colors.textSecondary }]}>Username:</Text>
              <Text style={[styles.value, { color: colors.text }]}>{user.username}</Text>
            </View>

            <View style={styles.infoRow}>
              <Text style={[styles.label, { color: colors.textSecondary }]}>Email:</Text>
              <Text style={[styles.value, { color: colors.text }]}>{user.email}</Text>
            </View>

            <View style={styles.infoRow}>
              <Text style={[styles.label, { color: colors.textSecondary }]}>Name:</Text>
              <Text style={[styles.value, { color: colors.text }]}>
                {user.first_name} {user.last_name || ''}
              </Text>
            </View>

            {user.is_agent && (
              <View style={[styles.agentBadge, { backgroundColor: colors.tint }]}>
                <Text style={styles.agentText}>Real Estate Agent</Text>
              </View>
            )}

            <TouchableOpacity
              style={[profileButtonStyles.button, { backgroundColor: colors.inputBackground, borderColor: colors.border }]}
              onPress={() => router.push('/user-profile/favorites')}
            >
              <Ionicons name="heart" size={20} color={colors.tint} style={profileButtonStyles.icon} />
              <View style={profileButtonStyles.buttonContent}>
                <Text style={[profileButtonStyles.buttonText, { color: colors.text }]}>
                  Favorite Properties
                </Text>
                <Text style={[profileButtonStyles.buttonSubtext, { color: colors.textSecondary }]}>
                  {userStats?.favorites_count || 0} saved
                </Text>
              </View>
              <Ionicons name="chevron-forward" size={20} color={colors.textSecondary} style={profileButtonStyles.chevron} />
            </TouchableOpacity>

            {(user.is_agent || user.is_superuser) && (
              <TouchableOpacity
                style={[profileButtonStyles.button, { backgroundColor: colors.inputBackground, borderColor: colors.border }]}
                onPress={() => router.push('/user-profile/my-properties')}
              >
                <Ionicons name="home" size={20} color={colors.tint} style={profileButtonStyles.icon} />
                <View style={profileButtonStyles.buttonContent}>
                  <Text style={[profileButtonStyles.buttonText, { color: colors.text }]}>
                    My Properties
                  </Text>
                  <Text style={[profileButtonStyles.buttonSubtext, { color: colors.textSecondary }]}>
                    {userStats?.properties_count || 0} listed
                  </Text>
                </View>
                <Ionicons name="chevron-forward" size={20} color={colors.textSecondary} style={profileButtonStyles.chevron} />
              </TouchableOpacity>
            )}

            {(user.is_agent || user.is_superuser) && (
              <TouchableOpacity
                style={[profileButtonStyles.button, { backgroundColor: colors.inputBackground, borderColor: colors.border }]}
                onPress={() => router.push('/dashboard/agent')}
              >
                <Ionicons name="bar-chart" size={20} color={colors.tint} style={profileButtonStyles.icon} />
                <View style={profileButtonStyles.buttonContent}>
                  <Text style={[profileButtonStyles.buttonText, { color: colors.text }]}>
                    Agent Dashboard
                  </Text>
                  <Text style={[profileButtonStyles.buttonSubtext, { color: colors.textSecondary }]}>
                    View performance metrics
                  </Text>
                </View>
                <Ionicons name="chevron-forward" size={20} color={colors.textSecondary} style={profileButtonStyles.chevron} />
              </TouchableOpacity>
            )}

            {/* Legal Links Section */}
            <View style={[styles.legalSection, { borderTopColor: colors.border }]}>
              <Text style={[styles.sectionTitle, { color: colors.text }]}>Legal</Text>
              <TouchableOpacity
                style={[profileButtonStyles.button, { backgroundColor: colors.inputBackground, borderColor: colors.border }]}
                onPress={() => router.push('/legal/privacy')}
              >
                <Ionicons name="shield-checkmark" size={20} color={colors.tint} style={profileButtonStyles.icon} />
                <View style={profileButtonStyles.buttonContent}>
                  <Text style={[profileButtonStyles.buttonText, { color: colors.text }]}>
                    Privacy Policy
                  </Text>
                </View>
                <Ionicons name="chevron-forward" size={20} color={colors.textSecondary} style={profileButtonStyles.chevron} />
              </TouchableOpacity>

              <TouchableOpacity
                style={[profileButtonStyles.button, { backgroundColor: colors.inputBackground, borderColor: colors.border }]}
                onPress={() => router.push('/legal/terms')}
              >
                <Ionicons name="document-text" size={20} color={colors.tint} style={profileButtonStyles.icon} />
                <View style={profileButtonStyles.buttonContent}>
                  <Text style={[profileButtonStyles.buttonText, { color: colors.text }]}>
                    Terms of Service
                  </Text>
                </View>
                <Ionicons name="chevron-forward" size={20} color={colors.textSecondary} style={profileButtonStyles.chevron} />
              </TouchableOpacity>
            </View>

            <View style={[styles.themeSection, { borderTopColor: colors.border }]}>
              <Text style={[styles.sectionTitle, { color: colors.text }]}>Color Theme</Text>
              <View style={styles.themeButtons}>
                <TouchableOpacity
                  style={[
                    styles.themeButton,
                    {
                      borderColor: colors.border,
                      backgroundColor: theme === 'light' ? colors.tint : colors.inputBackground
                    },
                  ]}
                  onPress={() => setTheme('light')}
                >
                  <Text
                    style={[
                      styles.themeButtonText,
                      { color: theme === 'light' ? '#fff' : colors.text },
                    ]}
                  >
                    Light
                  </Text>
                </TouchableOpacity>

                <TouchableOpacity
                  style={[
                    styles.themeButton,
                    {
                      borderColor: colors.border,
                      backgroundColor: theme === 'dark' ? colors.tint : colors.inputBackground
                    },
                  ]}
                  onPress={() => setTheme('dark')}
                >
                  <Text
                    style={[
                      styles.themeButtonText,
                      { color: theme === 'dark' ? '#fff' : colors.text },
                    ]}
                  >
                    Dark
                  </Text>
                </TouchableOpacity>

                <TouchableOpacity
                  style={[
                    styles.themeButton,
                    {
                      borderColor: colors.border,
                      backgroundColor: theme === 'system' ? colors.tint : colors.inputBackground
                    },
                  ]}
                  onPress={() => setTheme('system')}
                >
                  <Text
                    style={[
                      styles.themeButtonText,
                      { color: theme === 'system' ? '#fff' : colors.text },
                    ]}
                  >
                    System
                  </Text>
                </TouchableOpacity>
              </View>
              {theme === 'system' && (
                <Text style={[styles.systemNote, { color: colors.textSecondary }]}>
                  Using system setting: {colorScheme === 'dark' ? 'Dark' : 'Light'}
                </Text>
              )}
            </View>

            <TouchableOpacity style={[styles.logoutButton, { backgroundColor: colors.error }]} onPress={handleLogout}>
              <Text style={styles.logoutButtonText}>Logout</Text>
            </TouchableOpacity>
          </View>
        </ScrollView>

        {/* Logout Modal */}
        <Modal
          visible={showLogoutModal}
          transparent={true}
          animationType="fade"
          onRequestClose={() => setShowLogoutModal(false)}
        >
          <View style={styles.modalOverlay}>
            <View style={[styles.modalContent, { backgroundColor: colors.card }]}>
              <Text style={[styles.modalTitle, { color: colors.text }]}>Logout</Text>
              <Text style={[styles.modalMessage, { color: colors.textSecondary }]}>
                Are you sure you want to logout?
              </Text>
              <View style={styles.modalButtons}>
                <TouchableOpacity
                  style={[styles.modalButton, styles.cancelButton, { borderColor: colors.border }]}
                  onPress={() => setShowLogoutModal(false)}
                >
                  <Text style={[styles.cancelButtonText, { color: colors.text }]}>Cancel</Text>
                </TouchableOpacity>
                <TouchableOpacity
                  style={[styles.modalButton, styles.logoutConfirmButton, { backgroundColor: colors.error }]}
                  onPress={confirmLogout}
                >
                  <Text style={styles.logoutConfirmButtonText}>Logout</Text>
                </TouchableOpacity>
              </View>
            </View>
          </View>
        </Modal>
      </SafeAreaView>
    );
  }

  // User is not logged in
  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]} edges={['top']}>
      <ScrollView contentContainerStyle={styles.scrollContent}>
        <View style={[styles.loginCard, { backgroundColor: colors.card }]}>
          <Text style={[styles.title, { color: colors.text }]}>Login</Text>

          <TextInput
            style={[styles.input, {
              borderColor: colors.border,
              backgroundColor: colors.inputBackground,
              color: colors.text
            }]}
            placeholder="Email or Username"
            placeholderTextColor={colors.textSecondary}
            value={emailOrUsername}
            onChangeText={setEmailOrUsername}
            autoCapitalize="none"
            autoCorrect={false}
          />

          <View style={styles.passwordContainer}>
            <TextInput
              style={[styles.input, styles.passwordInput, {
                borderColor: colors.border,
                backgroundColor: colors.inputBackground,
                color: colors.text
              }]}
              placeholder="Password"
              placeholderTextColor={colors.textSecondary}
              value={password}
              onChangeText={setPassword}
              secureTextEntry={!showPassword}
              autoCapitalize="none"
              autoCorrect={false}
            />
            <TouchableOpacity
              style={styles.eyeButton}
              onPress={() => setShowPassword(!showPassword)}
            >
              <Ionicons
                name={showPassword ? 'eye-off-outline' : 'eye-outline'}
                size={22}
                color={colors.textSecondary}
              />
            </TouchableOpacity>
          </View>

          <TouchableOpacity
            style={[styles.loginButton, { backgroundColor: colors.tint }, isLogging && styles.disabledButton]}
            onPress={handleLogin}
            disabled={isLogging}
          >
            {isLogging ? (
              <ActivityIndicator color="#fff" />
            ) : (
              <Text style={styles.loginButtonText}>Login</Text>
            )}
          </TouchableOpacity>

          {/* Google Sign-In */}
          {googleRequest && (
            <>
              <View style={styles.separatorContainer}>
                <View style={[styles.separatorLine, { backgroundColor: colors.border }]} />
                <Text style={[styles.separatorText, { color: colors.textSecondary }]}>OR</Text>
                <View style={[styles.separatorLine, { backgroundColor: colors.border }]} />
              </View>

              {googleError && (
                <Text style={[styles.errorText, { color: colors.error }]}>{googleError}</Text>
              )}

              <GoogleSignInButton onPress={() => googlePrompt()} loading={googleLoading} />
            </>
          )}

          <View style={styles.registerContainer}>
            <Text style={[styles.registerText, { color: colors.textSecondary }]}>
              Don't have an account?
            </Text>
            <TouchableOpacity onPress={() => router.push('/register')}>
              <Text style={[styles.registerLink, { color: colors.tint }]}>
                Create Account
              </Text>
            </TouchableOpacity>
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    justifyContent: 'center',
  },
  profileCard: {
    margin: 20,
    padding: 20,
    borderRadius: 10,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  loginCard: {
    margin: 20,
    padding: 20,
    borderRadius: 10,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  profileHeader: {
    alignItems: 'center',
  },
  avatarContainer: {
    marginBottom: 16,
  },
  avatar: {
    width: 120,
    height: 120,
    borderRadius: 60,
  },
  avatarPlaceholder: {
    width: 120,
    height: 120,
    borderRadius: 60,
    justifyContent: 'center',
    alignItems: 'center',
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 20,
    textAlign: 'center',
  },
  input: {
    borderWidth: 1,
    borderRadius: 8,
    padding: 15,
    fontSize: 16,
    marginBottom: 15,
  },
  loginButton: {
    padding: 15,
    borderRadius: 8,
    alignItems: 'center',
    marginTop: 10,
  },
  disabledButton: {
    backgroundColor: '#ccc',
  },
  loginButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  noteText: {
    textAlign: 'center',
    color: '#666',
    fontSize: 12,
    marginTop: 20,
  },
  passwordContainer: {
    position: 'relative',
    marginBottom: 15,
  },
  passwordInput: {
    marginBottom: 0,
    paddingRight: 48,
  },
  eyeButton: {
    position: 'absolute',
    right: 12,
    top: 0,
    bottom: 0,
    justifyContent: 'center',
    alignItems: 'center',
    width: 40,
  },
  registerContainer: {
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: 20,
    gap: 6,
  },
  registerText: {
    fontSize: 14,
  },
  registerLink: {
    fontSize: 14,
    fontWeight: '600',
  },
  separatorContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginVertical: 20,
  },
  separatorLine: {
    flex: 1,
    height: 1,
  },
  separatorText: {
    marginHorizontal: 12,
    fontSize: 12,
    fontWeight: '500',
  },
  errorText: {
    textAlign: 'center',
    fontSize: 12,
    marginBottom: 12,
  },
  infoRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 10,
    borderBottomWidth: 1,
  },
  label: {
    fontSize: 16,
    fontWeight: '500',
  },
  value: {
    fontSize: 16,
    flex: 1,
    textAlign: 'right',
  },
  agentBadge: {
    paddingHorizontal: 15,
    paddingVertical: 5,
    borderRadius: 20,
    alignSelf: 'flex-start',
    marginTop: 15,
  },
  agentText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: 'bold',
  },
  statsContainer: {
    marginTop: 20,
    paddingTop: 20,
    borderTopWidth: 1,
  },
  statsTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 15,
    textAlign: 'center',
  },
  statsRow: {
    flexDirection: 'row',
    justifyContent: 'space-around',
  },
  statItem: {
    alignItems: 'center',
  },
  statNumber: {
    fontSize: 28,
    fontWeight: 'bold',
  },
  statLabel: {
    fontSize: 14,
    marginTop: 5,
  },
  logoutButton: {
    padding: 15,
    borderRadius: 8,
    alignItems: 'center',
    marginTop: 5,
  },
  logoutButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  legalSection: {
    marginTop: 10,
    paddingTop: 20,
    borderTopWidth: 1,
  },
  themeSection: {
    marginTop: 10,
    paddingTop: 20,
    borderTopWidth: 1,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 15,
    textAlign: 'center',
  },
  themeButtons: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    marginBottom: 10,
  },
  themeButton: {
    flex: 1,
    marginHorizontal: 5,
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderRadius: 8,
    borderWidth: 1,
    alignItems: 'center',
  },
  activeThemeButton: {
  },
  themeButtonText: {
    fontSize: 14,
    fontWeight: '500',
  },
  activeThemeButtonText: {
    color: '#fff',
  },
  systemNote: {
    textAlign: 'center',
    fontSize: 12,
    marginTop: 8,
    fontStyle: 'italic',
  },
  favoriteButton: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    borderRadius: 8,
    borderWidth: 1,
    // marginTop: 5,
    // marginBottom: 5,
  },
  buttonIcon: {
    marginRight: 12,
  },
  buttonContent: {
    flex: 1,
    marginLeft: 12,
  },
  favoriteButtonText: {
    fontSize: 16,
    fontWeight: '600',
  },
  favoriteButtonSubtext: {
    fontSize: 14,
    fontStyle: 'italic',
  },
  // Modal styles
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  modalContent: {
    padding: 24,
    borderRadius: 12,
    width: '80%',
    maxWidth: 300,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: '600',
    marginBottom: 12,
    textAlign: 'center',
  },
  modalMessage: {
    fontSize: 16,
    marginBottom: 24,
    textAlign: 'center',
  },
  modalButtons: {
    flexDirection: 'row',
    gap: 12,
  },
  modalButton: {
    flex: 1,
    paddingVertical: 12,
    paddingHorizontal: 20,
    borderRadius: 8,
    alignItems: 'center',
  },
  cancelButton: {
    borderWidth: 1,
  },
  cancelButtonText: {
    fontSize: 16,
    fontWeight: '600',
  },
  logoutConfirmButton: {
    backgroundColor: '#FF3B30',
  },
  logoutConfirmButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
});
