import { createRouter, createWebHistory } from 'vue-router'
import FriendIndex from "@/views/friend/FriendIndex.vue";
import CreateIndex from "@/views/create/CreateIndex.vue";
import NotFoundIndex from "@/views/error/NotFoundIndex.vue";
import HomepageIcon from "@/components/navbar/icons/HomepageIcon.vue";
import LoginIndex from "@/views/user/account/LoginIndex.vue";
import RegisterIndex from "@/views/user/account/RegisterIndex.vue";
import SpaceIndex from "@/views/user/space/SpaceIndex.vue";
import ProfileIndex from "@/views/user/profile/ProfileIndex.vue";
import UpdateCharacter from "@/views/create/character/UpdateCharacter.vue";
import LearningCoachIndex from "@/views/learning/LearningCoachIndex.vue";
import TasksIndex from "@/views/learning/TasksIndex.vue";
import { useUserStore } from "@/stores/user.js";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    // {
    //   path: '/',
    //   name: 'home',
    //   component: () => import('../App.vue')
    // },
    {
      path: '/',
      name: 'home-index',
      component: LearningCoachIndex,
      meta: {
        needLogin: true,
      }
    },
    {
      path: '/create/character/update/:character_id/',
      component: UpdateCharacter,
      name: 'update-character',
      meta: {
        needLogin: true,
      },
    },

    {
      path: '/friend/',
      name: 'friend-index',
      component: FriendIndex,
      meta: {
        needLogin: true,
      }
    },
    {
      path: '/create/',
      name: 'create-index',
      component: CreateIndex,
      meta: {
        needLogin: true,
      }
    },
    {
      path: '/404/',
      name: '404',
      component: NotFoundIndex,
      meta: {
        needLogin: false,
      }
    },
    {
      path: '/user/account/register',
      name: 'user-register',
      component: RegisterIndex,
      meta: {
        needLogin: false,
      }
    },
    {
      path: '/user/account/login',
      name: 'user-login',
      component: LoginIndex,
      meta: {
        needLogin: false,
      }
    },
    {
      path: '/user/space/:user_id/',
      name: 'user-space-index',
      component: SpaceIndex,
      meta: {
        needLogin: false,
      }
    },
    {
      path: '/user/profile',
      name: 'user-profile',
      component: ProfileIndex,
      meta: {
        needLogin: true,
      }
    },
    {
      path: '/tasks/',
      name: 'tasks-index',
      component: TasksIndex,
      meta: {
        needLogin: true,
      }
    },
    {
      path: '/learning/',
      name: 'learning-coach',
      component: LearningCoachIndex,
      meta: {
        needLogin: true,
      }
    },
    {
      path: '/:pathMatch(.*)*',
      component: NotFoundIndex,
      name: 'not-found',
      meta: {
        needLogin: false,
      }
    }
  ],
})

//跳转：页面需要登录使用，已从云端加载完信息，用户未登录
router.beforeEach((to) => {
  const user = useUserStore()
  if (to.meta.needLogin && user.hasPulledUserInfo && !user.isLogin()) {
    return { name: 'user-login' }
  }
})

export default router
