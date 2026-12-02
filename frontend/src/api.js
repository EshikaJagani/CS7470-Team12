// - Eshika
// soo this is the 1 place for talking to our python server on az 
// and this is same idea as services/api.ts in my psychology-frontend project
// ref: https://axios-http.com/docs/instance
import axios from 'axios'

// the server addr comes from env local or repo variable VITE_API_URL in github pages
export const API_URL = import.meta.env.VITE_API_URL

const api = axios.create({
  baseURL: API_URL,
  // if server doesnt answer in 5 sec we will give up on that window n try the next one
  timeout: 5000,
})

export default api
