import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:3000/api',
  timeout: 10000,
});

// Dashboard
export const fetchStats = () => api.get('/stats');

// Client Management
export const fetchClients = () => api.get('/clients');
export const fetchClientHistory = (ip) => api.get(`/client_history/${ip}`);
export const fetchClientRules = (ip) => api.get(`/clients/${ip}/rules`);
export const addClientRule = (ip, rule) => api.post(`/clients/${ip}/rules`, rule);
export const deleteClientRule = (ip, ruleId) => api.delete(`/clients/${ip}/rules/${ruleId}`);
export const isolateClient = (ip) => api.post(`/clients/${ip}/isolate`);
export const approveClient = (ip) => api.post(`/clients/${ip}/approve`);
export const disapproveClient = (ip) => api.post(`/clients/${ip}/disapprove`);

// Policy Engine (Global)
export const fetchPolicies = () => api.get('/policies');
export const addPolicy = (policy) => api.post('/policies', policy);
export const deletePolicy = (id) => api.delete(`/policies/${id}`);

export default api;
