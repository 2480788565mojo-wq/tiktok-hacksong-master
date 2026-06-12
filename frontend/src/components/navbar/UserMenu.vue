<script setup>

import {useUserStore} from "@/stores/user.js";
import UserSpaceIcon from "@/components/navbar/icons/UserSpaceIcon.vue";
import UserLogoutIcon from "@/components/navbar/icons/UserLogoutIcon.vue";
import UserProfileIcon from "@/components/navbar/icons/UserProfileIcon.vue";
import api from "@/js/http/api.js";
import {useRouter} from "vue-router";

const user = useUserStore()
const router = useRouter()
function closeMenu() {
  const element = document.activeElement
  if (element && element instanceof HTMLElement) element.blur()
}
async function handleLogout() {
  try{
    const res = await api.post('/api/user/account/logout/')
    if(res.data.result === 'success') {
      user.logout()
      await router.push({name: 'home-index'})
    }
  }catch(err){

  }
}

</script>

<template>
  <div class="dropdown dropdown-end">
    <div tabindex="0" role="button" class="btn btn-circle w-10 h-10 mr-6 overflow-hidden p-0">
      <img :src="user.photo" class="w-full h-full object-cover" />
    </div>

    <ul tabindex="-1" class="dropdown-content menu bg-base-100 rounded-box z-1 w-52 p-2 shadow-sm glass-card">
      <li>
        <RouterLink  @click="closeMenu" :to="{name: 'user-space-index', params: {user_id: user.id}}">
          <div class="w-11 h-11 rounded-full overflow-hidden">
            <img :src="user.photo" class="w-full h-full object-cover" />
          </div>
          <span class="text-base font-bold line-clamp-1 break-all">{{user.username}}</span>
        </RouterLink>
      </li>
      <li></li>
      <li>
        <RouterLink  @click="closeMenu" :to="{name: 'user-space-index', params: {user_id: user.id}}" class="py-3.5 font-bold hover:bg-white/50 rounded-lg transition-all">
          <UserSpaceIcon/>
          个人空间
        </RouterLink>
      </li>
      <li>
        <RouterLink  @click="closeMenu" :to="{name: 'user-profile'}" class="py-3.5 font-bold hover:bg-white/50 rounded-lg transition-all">
          <UserProfileIcon/>
          编辑资料
        </RouterLink>
      </li>
      <li></li>
      <li>
        <a  @click="handleLogout" class="py-3.5 font-bold hover:bg-red-50 rounded-lg transition-all text-red-600">
          <UserLogoutIcon/>
          退出登录
        </a>
      </li>
    </ul>
  </div>
</template>

<style scoped>

</style>