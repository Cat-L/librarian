import { Provide } from '@midwayjs/core';
import axios from 'axios';

export interface SearchRequest {
  collection_name: string;
  embedding: number[];
  top_k?: number;
  expr?: string;
}

export interface SearchResult {
  id: number;
  distance: number;
  entity: any;
}

@Provide()
export class MilvusService {
  // Data Archiver API 地址
  private readonly DATA_ARCHIVER_URL = process.env.DATA_ARCHIVER_URL || 'http://localhost:8002';

  /**
   * 向量相似度搜索
   */
  async search(request: SearchRequest): Promise<SearchResult[]> {
    try {
      const response = await axios.post(`${this.DATA_ARCHIVER_URL}/search`, request);
      
      if (response.data.success) {
        return response.data.results;
      } else {
        throw new Error('Search failed');
      }
    } catch (error) {
      console.error('Milvus search error:', error);
      throw error;
    }
  }

  /**
   * 基于用户偏好搜索推荐内容
   * @param userPreferenceVector 用户偏好向量
   * @param roiType ROI 类型过滤 (1=leg, 2=chest, 3=hip, 4=torso)
   * @param topK 返回结果数
   */
  async recommendByROI(
    userPreferenceVector: number[],
    roiType?: number,
    topK = 20
  ): Promise<SearchResult[]> {
    const expr = roiType ? `roi_type == ${roiType}` : undefined;

    return await this.search({
      collection_name: 'visual_body_roi',
      embedding: userPreferenceVector,
      top_k: topK,
      expr,
    });
  }

  /**
   * 基于全局特征搜索相似内容
   */
  async recommendByGlobal(
    embedding: number[],
    topK = 20
  ): Promise<SearchResult[]> {
    return await this.search({
      collection_name: 'visual_global',
      embedding,
      top_k: topK,
    });
  }
}
