#ifndef DYNARRAY_HPP
#define DYNARRAY_HPP

#include <algorithm>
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
    size_type size_ = 0;
    pointer data_ = nullptr;

  public:
    Dynarray() = default;

    explicit Dynarray(size_type n)
      : size_(n)
      , data_(n == 0 ? nullptr : new value_type[n]{})
    {
    }

    Dynarray(size_type n, const value_type& x)
      : Dynarray(n)
    {
        for (size_type i = 0; i < size_; ++i) {
            data_[i] = x;
        }
    }

    template<typename ForwardIter,
             typename = std::enable_if_t<
                 std::is_base_of_v<std::forward_iterator_tag,
                                   typename std::iterator_traits<ForwardIter>::iterator_category>>>
    Dynarray(ForwardIter begin, ForwardIter end)
      : Dynarray(static_cast<size_type>(std::distance(begin, end)))
    {
        for (size_type i = 0; i < size_; ++i, ++begin) {
            data_[i] = *begin;
        }
    }

    ~Dynarray() { delete[] data_; }

    Dynarray(const Dynarray& inpt)
      : Dynarray(inpt.size_)
    {
        for (size_type i = 0; i < size_; ++i) {
            data_[i] = inpt.data_[i];
        }
    }

    Dynarray& operator=(const Dynarray& inpt)
    {
        if (this != &inpt) {
            Dynarray copy(inpt);
            *this = std::move(copy);
        }
        return *this;
    }

    Dynarray(Dynarray&& inpt) noexcept
      : size_(inpt.size_)
      , data_(inpt.data_)
    {
        inpt.size_ = 0;
        inpt.data_ = nullptr;
    }

    Dynarray& operator=(Dynarray&& inpt) noexcept
    {
        if (this != &inpt) {
            delete[] data_;

            size_ = inpt.size_;
            data_ = inpt.data_;

            inpt.size_ = 0;
            inpt.data_ = nullptr;
        }
        return *this;
    }

    size_type size() const { return size_; }

    bool empty() const { return size_ == 0; }

    reference operator[](size_type i) { return data_[i]; }
    const_reference operator[](size_type i) const { return data_[i]; }

    reference at(size_type i)
    {
        if (i >= size_) {
            throw std::out_of_range{ "Dynarray index out of range!" };
        }
        return data_[i];
    }

    const_reference at(size_type i) const
    {
        if (i >= size_) {
            throw std::out_of_range{ "Dynarray index out of range!" };
        }
        return data_[i];
    }

    iterator begin() { return data_; }
    iterator end() { return data_ + size_; }
    const_iterator begin() const { return data_; }
    const_iterator end() const { return data_ + size_; }
    const_iterator cbegin() const { return begin(); }
    const_iterator cend() const { return end(); }

    reverse_iterator rbegin() { return reverse_iterator(end()); }
    reverse_iterator rend() { return reverse_iterator(begin()); }
    const_reverse_iterator rbegin() const { return const_reverse_iterator(end()); }
    const_reverse_iterator rend() const { return const_reverse_iterator(begin()); }
    const_reverse_iterator crbegin() const { return rbegin(); }
    const_reverse_iterator crend() const { return rend(); }

    friend bool operator==(const Dynarray& lhs, const Dynarray& rhs)
    {
        return std::equal(lhs.begin(), lhs.end(), rhs.begin(), rhs.end());
    }

    friend bool operator!=(const Dynarray& lhs, const Dynarray& rhs) { return !(lhs == rhs); }

    friend bool operator<(const Dynarray& lhs, const Dynarray& rhs)
    {
        return std::lexicographical_compare(lhs.begin(), lhs.end(), rhs.begin(), rhs.end());
    }

    friend bool operator>(const Dynarray& lhs, const Dynarray& rhs) { return rhs < lhs; }

    friend bool operator<=(const Dynarray& lhs, const Dynarray& rhs) { return !(rhs < lhs); }

    friend bool operator>=(const Dynarray& lhs, const Dynarray& rhs) { return !(lhs < rhs); }

    friend std::ostream& operator<<(std::ostream& os, const Dynarray& a)
    {
        os << '[';
        for (size_type i = 0; i < a.size_; ++i) {
            if (i != 0) {
                os << ", ";
            }
            os << a.data_[i];
        }
        return os << ']';
    }
};

template<typename ForwardIter>
Dynarray(ForwardIter, ForwardIter)
    -> Dynarray<typename std::iterator_traits<ForwardIter>::value_type>;

#endif
