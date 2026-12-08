import { defineStore } from 'pinia'
import axios from 'axios'
import { apiConfig } from '../../config/api'

// 与后端 add_tags.py 的固定词表保持一致
export const TAGS = ['政策', '经济', '科技', '民生', '国际', '军事',
  '教育', '医疗', '文化', '体育', '环保', '交通']

export const useNewsStore = defineStore('news', {
  state: () => ({
    newsList: [],
    newsDetail: {},
    categories: [],
    currentCategory: 1,
    activeTag: '',        // 空字符串表示不按标签筛选
    loading: false,
    refreshing: false,
    finished: false,
    categoriesLoading: false
  }),

  actions: {
    // 获取新闻分类
    async getCategories() {
      if (this.categoriesLoading) return
      this.categoriesLoading = true
      try {
        const response = await axios.get(`${apiConfig.baseURL}/api/news/categories`)
        if (response.data && response.data.code === 200) {
          this.categories = [...response.data.data, { id: 10, name: '更多' }]
          if (!this.currentCategory && this.categories.length > 0) {
            this.currentCategory = this.categories[0].id
          }
        }
      } catch (error) {
        console.error('获取新闻分类失败:', error)
        this.categories = [
          { id: 1, name: '头条' },
          { id: 2, name: '社会' },
          { id: 3, name: '国内' },
          { id: 4, name: '国际' },
          { id: 5, name: '娱乐' },
          { id: 6, name: '体育' },
          { id: 7, name: '科技' }
        ]
      } finally {
        this.categoriesLoading = false
      }
    },

    // 切换分类：清空标签筛选
    changeCategory(categoryId) {
      if (this.currentCategory === categoryId && !this.activeTag) return
      this.currentCategory = categoryId
      this.activeTag = ''
      this.newsList = []
      this.finished = false
      this.getNewsList(true)
    },

    // 切换标签：传空串表示取消标签筛选
    changeTag(tag) {
      this.activeTag = tag || ''
      this.newsList = []
      this.finished = false
      this.getNewsList(true)
    },

    // 获取新闻列表（分类模式 / 标签模式共用）
    async getNewsList(isRefresh = false) {
      if (this.loading) return
      if (!isRefresh && this.finished) return

      if (isRefresh) {
        this.refreshing = true
        this.newsList = []
        this.finished = false
      }
      this.loading = true

      try {
        const page = isRefresh ? 1 : Math.ceil(this.newsList.length / 10) + 1
        const params = { page, pageSize: 10 }
        let url = `${apiConfig.baseURL}/api/news/list`

        if (this.activeTag) {
          url = `${apiConfig.baseURL}/api/news/by_tag`
          params.tag = this.activeTag
        } else {
          params.categoryId = this.currentCategory
        }

        const response = await axios.get(url, { params })

        if (response.data && response.data.code === 200) {
          const data = response.data.data
          const newsData = data.list || []

          this.newsList = isRefresh ? newsData : [...this.newsList, ...newsData]

          // 标签接口有 total/hasMore，分类接口按返回条数判断
          if (data.hasMore !== undefined) {
            this.finished = !data.hasMore
          } else if (newsData.length < params.pageSize) {
            this.finished = true
          }
        }
      } catch (error) {
        console.error('获取新闻列表失败:', error)
      } finally {
        this.loading = false
        this.refreshing = false
      }
    },

    // 获取新闻详情
    async getNewsDetail(id) {
      try {
        const response = await axios.get(`${apiConfig.baseURL}/api/news/detail?id=${id}`)
        if (response.data && response.data.code === 200) {
          this.newsDetail = response.data.data
        } else {
          console.error('获取新闻详情失败: 接口返回错误')
        }
      } catch (error) {
        console.error('获取新闻详情失败:', error)
      }
    },

    // 获取分类名称
    getCategoryName(categoryId) {
      const category = this.categories.find(item => item.id === categoryId)
      return category ? category.name : '未知'
    }
  }
})