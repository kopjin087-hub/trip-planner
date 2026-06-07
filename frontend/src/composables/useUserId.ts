/**
 * localStorage-based user ID for cross-session preference memory
 */
const USER_ID_KEY = 'trip_planner_user_id'

export function useUserId(): string {
  let id = localStorage.getItem(USER_ID_KEY)
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem(USER_ID_KEY, id)
  }
  return id
}
