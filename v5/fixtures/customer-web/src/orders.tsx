function Orders() { return <Route path="/orders" element={<OrdersPage/>}/>; }
function submitOrder() { return api.post('/orders', {}); }
