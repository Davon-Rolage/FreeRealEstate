import {useGoogleAuthContext} from '../contexts/GoogleAuthContext';

export function useGoogleAuth() {
  const {promptAsync, loading, error} = useGoogleAuthContext();
  return {
    request: promptAsync !== null,
    promptAsync: promptAsync ?? (() => Promise.resolve()),
    loading,
    error,
  };
}
