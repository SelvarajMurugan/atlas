// Synthetic representative React source; not Samsung implementation.
export function SignInPage() {
  return <button onClick={handleSubmit}>Sign In</button>;
}
async function handleSubmit() {
  const result = await signIn();
  dispatch(setAuth(result));
}
async function signIn() {
  return api.post('/api/auth/signin', { demo: true });
}
function setAuth(result) {
  return { type: 'auth/update', payload: result };
}
