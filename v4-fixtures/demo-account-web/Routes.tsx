// Synthetic route and state examples, not deployed code.
function AccountRoutes() {
  return <Route path="/signin" element={<SignInPage />} />;
}
function goToSignIn() { navigate('/signin'); }
const signInThunk = createAsyncThunk('auth/signin', async () => api.post('/api/auth/signin', {demo:true}));
function submitDemo() { dispatch(signInThunk()); }
