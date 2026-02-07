def get_similarity_score(query: str, faq_question: str) -> float:
    """
    使用简单的字符串匹配算法，计算query和faq_question的相似度得分
    (备注：实际生产环境下，可以通过更复杂的算法，比如进行embedding再来计算余弦相似度等，来计算相似度得分)
    """
    """
        # 1、算法一：使用一个包：difflib.SequenceMatcher
        # 底层原理：递归地比较两个字符串的最长公共子序列
            # 例如： a = abcdef b = rtabcedgef
            # 第一步：找到这两个字符串里面最长的公共子序列：abc
            # 第二步：把a串切成三部分["","abc","def"] 把b串同样也切成三部分:["rt","abc","edgef"]
            # 第三步：分别比较a串和b串左侧和右侧的部分，再找出公共最长子序列，依此类推，直到找不到最长公共子序列
            # 第四步：计算得分：2*所有最长公共子序列的长度和 / (a的长度+b的长度)
            # 通过该算法，能够捕捉到query和faq_question之间的带位置信息的相似度
        # 该算法的问题：
            # 举例：query: 密码忘记了怎么办，question：忘记了密码怎么办 
            # 针对于这种基本包含的关键词一致，但是关键词的语序位置不一样的匹配，得分会偏低
    """
    from difflib import SequenceMatcher
    sequence_matcher = SequenceMatcher(None, query, faq_question)
    score = sequence_matcher.ratio()

    # 2、算法二：实现一个算法，只计算query包含的关键词/字和question包含的关键词/字，所构成一个词袋，之间的相似度。
    # 此处引入Jaccard相似度：Jaccard相似度用来计算两个集合之间的相似度
    # Jaccard相似度的定义： set a 和 set b 的交集的元素数量 / (set a 和 set b 的并集的数量)
    a = set(list(query))
    b = set(list(faq_question))
    jaccard_score = len(a.intersection(b)) / len(a.union(b))

    # 3、对这两个分数做一个加权
    return 0.6 * score + 0.4 * jaccard_score