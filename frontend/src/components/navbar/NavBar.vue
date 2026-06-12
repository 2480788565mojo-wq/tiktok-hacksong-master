<script setup>

import MenuIcon from "@/components/navbar/icons/MenuIcon.vue";
import HomepageIcon from "@/components/navbar/icons/HomepageIcon.vue";
import FriendIcon from "@/components/navbar/icons/FriendIcon.vue";
import TaskIcon from "@/components/navbar/icons/TaskIcon.vue";
import {useUserStore} from "@/stores/user.js";
import UserMenu from "@/components/navbar/UserMenu.vue";
import ThemeToggle from "@/components/navbar/ThemeToggle.vue";

const user = useUserStore()

</script>

<template>
  <div class="drawer lg:drawer-open">
    <input id="my-drawer-4" type="checkbox" class="drawer-toggle" />
    <div class="drawer-content flex flex-col min-h-screen">
      <!-- 顶部 Navbar -->
      <nav class="navbar w-full glass-card sticky top-0 z-50 px-2 md:px-3 border-b border-[#dff4cd]">
        <div class="navbar-start">
          <label for="my-drawer-4" aria-label="open sidebar" class="btn btn-square btn-ghost hover:bg-[#eefbe3] transition-all duration-300 lg:flex hidden rounded-xl">
            <MenuIcon/>
          </label>
          <div class="px-3 font-extrabold text-2xl gradient-text tracking-tight">AI抖音学习教练</div>
        </div>
        <div class="navbar-end">
          <RouterLink v-if="user.hasPulledUserInfo && !user.isLogin()" :to="{name:'user-login'}" class="btn btn-gradient hover-lift min-h-10 h-10 px-6">
            登录
          </RouterLink>
          <UserMenu v-else-if="user.isLogin()" />
        </div>
      </nav>

      <!-- 页面内容 -->
      <div class="fade-in flex-1 pb-18 lg:pb-0">
        <div class="page-shell section-gap">
          <slot></slot>
        </div>
      </div>

      <!-- 移动端底部导航 -->
      <div class="lg:hidden fixed bottom-0 left-0 right-0 z-50 flex items-center justify-around h-15 bg-white/95 backdrop-blur border-t border-[#dff4cd] shadow-[0_-4px_18px_rgba(88,204,2,0.08)]">
        <RouterLink :to="{name:'home-index'}" class="flex flex-col items-center gap-0.5 px-4 py-1 text-gray-400" active-class="!text-[#58cc02] font-semibold">
          <HomepageIcon />
          <span class="text-[11px] leading-none">首页</span>
        </RouterLink>
        <RouterLink :to="{name:'tasks-index'}" class="flex flex-col items-center gap-0.5 px-4 py-1 text-gray-400" active-class="!text-[#58cc02] font-semibold">
          <TaskIcon />
          <span class="text-[11px] leading-none">任务</span>
        </RouterLink>
        <RouterLink :to="{name:'friend-index'}" class="flex flex-col items-center gap-0.5 px-4 py-1 text-gray-400" active-class="!text-[#58cc02] font-semibold">
          <FriendIcon />
          <span class="text-[11px] leading-none">教练</span>
        </RouterLink>
      </div>
    </div>

    <!-- 桌面端侧边栏 -->
    <div class="drawer-side is-drawer-close:overflow-visible z-[100]">
      <label for="my-drawer-4" aria-label="close sidebar" class="drawer-overlay"></label>
      <div class="flex min-h-full flex-col items-start glass-card is-drawer-close:w-16 is-drawer-open:w-64">
        <ul class="menu w-full grow p-2">
          <li class="mb-2">
            <RouterLink :to="{name:'home-index'}" active-class="menu-focus bg-[#e9f9dd] text-[#2d7d0d]" class="is-drawer-close:tooltip is-drawer-close:tooltip-right py-3 rounded-xl hover:bg-[#f2fbe9] transition-all duration-300" data-tip="首页">
              <homepage-icon/>
              <span class="is-drawer-close:hidden ml-2 whitespace-nowrap font-medium">首页</span>
            </RouterLink>
          </li>
          <li class="mb-2">
            <RouterLink :to="{name:'tasks-index'}" active-class="menu-focus bg-[#e9f9dd] text-[#2d7d0d]" class="is-drawer-close:tooltip is-drawer-close:tooltip-right py-3 rounded-xl hover:bg-[#f2fbe9] transition-all duration-300" data-tip="任务">
              <task-icon/>
              <span class="is-drawer-close:hidden ml-2 whitespace-nowrap font-medium">任务</span>
            </RouterLink>
          </li>
          <li class="mb-2">
            <RouterLink :to="{name:'friend-index'}" active-class="menu-focus bg-[#e9f9dd] text-[#2d7d0d]" class="is-drawer-close:tooltip is-drawer-close:tooltip-right py-3 rounded-xl hover:bg-[#f2fbe9] transition-all duration-300" data-tip="教练">
              <friend-icon/>
              <span class="is-drawer-close:hidden ml-2 whitespace-nowrap font-medium">教练</span>
            </RouterLink>
          </li>
        </ul>
        <div class="w-full p-4 mt-auto">
          <div class="is-drawer-close:tooltip is-drawer-close:tooltip-right" data-tip="切换主题">
            <ThemeToggle />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
:deep(.tooltip) {
  z-index: 9999 !important;
}
:deep(.tooltip:before) {
  z-index: 9999 !important;
}
</style>
