#ifndef DYNARRAY_HPP
#define DYNARRAY_HPP

#include <cstddef>
#include <iterator>
#include <ostream>
#include <stdexcept>
#include <type_traits>
#include <utility>

template<typename T>
class Dynarray
{
    static_assert(!std::is_reference_v<T>, "Dynarray<T>: T must not be a reference type.");
    static_assert(std::is_same_v<T, std::remove_cv_t<T>>,
                  "Dynarray<T>: T must not be const- or volatile-qualified.");

  public:
    using size_type = std::size_t;
    using value_type = T;
    using pointer = T*;
    using reference = T&;
    using const_pointer = const T*;
    using const_reference = const T&;
    using iterator = T*;
    using const_iterator = const T*;
    using difference_type = std::ptrdiff_t;
    using reverse_iterator = std::reverse_iterator<iterator>;
    using const_reverse_iterator = std::reverse_iterator<const_iterator>;

  private:
    size_type m_length = 0;
    pointer m_storage = nullptr;

  public:
    Dynarray() = default;

    explicit Dynarray(size_type n)
      : m_length{ n }
      , m_storage{ n == 0 ? nullptr : new value_type[n]{} }
    {
    }

    Dynarray(size_type n, const value_type& x)
      : Dynarray(n)
    {
        for (size_type i = 0; i != m_length; ++i)
            m_storage[i] = x;
    }

    template<typename ForwardIter,
             typename = std::enable_if_t<
                 std::is_base_of_v<std::forward_iterator_tag,
                                   typename std::iterator_traits<ForwardIter>::iterator_category>>>
    Dynarray(ForwardIter begin, ForwardIter end)
      : Dynarray(static_cast<size_type>(std::distance(begin, end)))
    {
        for (size_type i = 0; i != m_length; ++i, ++begin)
            m_storage[i] = *begin;
    }

    Dynarray(const Dynarray& other)
      : Dynarray(other.m_length)
    {
        for (size_type i = 0; i != m_length; ++i)
            m_storage[i] = other.m_storage[i];
    }

    Dynarray(Dynarray&& other) noexcept
      : m_length{ other.m_length }
      , m_storage{ other.m_storage }
    {
        other.m_length = 0;
        other.m_storage = nullptr;
    }

    Dynarray& operator=(const Dynarray& other)
    {
        if (this != &other) {
            Dynarray copy(other);
            swap(copy);
        }
        return *this;
    }

    Dynarray& operator=(Dynarray&& other) noexcept
    {
        if (this != &other) {
            delete[] m_storage;
            m_length = other.m_length;
            m_storage = other.m_storage;
            other.m_length = 0;
            other.m_storage = nullptr;
        }
        return *this;
    }

    ~Dynarray() { delete[] m_storage; }

    void swap(Dynarray& other) noexcept
    {
        std::swap(m_length, other.m_length);
        std::swap(m_storage, other.m_storage);
    }

    size_type size() const { return m_length; }

    bool empty() const { return m_length == 0; }

    reference operator[](size_type i) { return m_storage[i]; }
    const_reference operator[](size_type i) const { return m_storage[i]; }

    reference at(size_type i)
    {
        if (i >= m_length)
            throw std::out_of_range{ "Dynarray index out of range!" };
        return m_storage[i];
    }

    const_reference at(size_type i) const
    {
        if (i >= m_length)
            throw std::out_of_range{ "Dynarray index out of range!" };
        return m_storage[i];
    }

    iterator begin() { return m_storage; }
    iterator end() { return m_storage + m_length; }
    const_iterator begin() const { return m_storage; }
    const_iterator end() const { return m_storage + m_length; }
    const_iterator cbegin() const { return begin(); }
    const_iterator cend() const { return end(); }

    reverse_iterator rbegin() { return reverse_iterator(end()); }
    reverse_iterator rend() { return reverse_iterator(begin()); }
    const_reverse_iterator rbegin() const { return const_reverse_iterator(end()); }
    const_reverse_iterator rend() const { return const_reverse_iterator(begin()); }
    const_reverse_iterator crbegin() const { return rbegin(); }
    const_reverse_iterator crend() const { return rend(); }
};

template<typename ForwardIter>
Dynarray(ForwardIter, ForwardIter)
    -> Dynarray<typename std::iterator_traits<ForwardIter>::value_type>;

// == and != rely only on T's operator==.
template<typename T>
bool
operator==(const Dynarray<T>& lhs, const Dynarray<T>& rhs)
{
    if (lhs.size() != rhs.size())
        return false;
    for (std::size_t i = 0; i != lhs.size(); ++i)
        if (!(lhs[i] == rhs[i]))
            return false;
    return true;
}

template<typename T>
bool
operator!=(const Dynarray<T>& lhs, const Dynarray<T>& rhs)
{
    return !(lhs == rhs);
}

// Lexicographical comparison; relies only on T's operator<.
template<typename T>
bool
operator<(const Dynarray<T>& lhs, const Dynarray<T>& rhs)
{
    std::size_t n = lhs.size() < rhs.size() ? lhs.size() : rhs.size();
    for (std::size_t i = 0; i != n; ++i) {
        if (lhs[i] < rhs[i])
            return true;
        if (rhs[i] < lhs[i])
            return false;
    }
    return lhs.size() < rhs.size();
}

template<typename T>
bool
operator>(const Dynarray<T>& lhs, const Dynarray<T>& rhs)
{
    return rhs < lhs;
}

template<typename T>
bool
operator<=(const Dynarray<T>& lhs, const Dynarray<T>& rhs)
{
    return !(rhs < lhs);
}

template<typename T>
bool
operator>=(const Dynarray<T>& lhs, const Dynarray<T>& rhs)
{
    return !(lhs < rhs);
}

template<typename T>
std::ostream&
operator<<(std::ostream& os, const Dynarray<T>& a)
{
    os << '[';
    for (std::size_t i = 0; i != a.size(); ++i) {
        if (i != 0)
            os << ", ";
        os << a[i];
    }
    return os << ']';
}

#endif
