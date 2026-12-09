#ifndef EXPR_TYPE_CHECK_HPP
#define EXPR_TYPE_CHECK_HPP

#include "expr.hpp"

namespace type_check_detail {

inline bool
isArithmetic(ExprType t)
{
    return t == ExprType::Integer || t == ExprType::Float;
}

inline bool
isError(ExprType t)
{
    return t == ExprType::ErrorType;
}

/// Common arithmetic type of two arithmetic types.
inline ExprType
commonArithType(ExprType a, ExprType b)
{
    return (a == ExprType::Integer && b == ExprType::Integer) ? ExprType::Integer : ExprType::Float;
}

} // namespace type_check_detail

class TypeCheckVisitor : public ExprNodeVisitor
{
    // Type-checks a child expression and returns its type.
    ExprType check(const Expr& expr)
    {
        expr.accept(*this);
        return expr.getType();
    }

  public:
    // Variables and constants already have their types.
    void visit(Variable&) override {}
    void visit(IntegerConstant&) override {}
    void visit(FloatConstant&) override {}
    void visit(BooleanConstant&) override {}

    void visit(UnaryArithOp& u) override
    {
        using namespace type_check_detail;
        auto e = check(u.getOperand());
        u.setType(isArithmetic(e) ? e : ExprType::ErrorType);
    }

    void visit(LogicalNotOp& l) override
    {
        auto e = check(l.getOperand());
        l.setType(e == ExprType::Boolean ? ExprType::Boolean : ExprType::ErrorType);
    }

    void visit(BinaryArithOp& b) override
    {
        using namespace type_check_detail;
        auto e = check(b.getLHS());
        auto f = check(b.getRHS());
        b.setType(isArithmetic(e) && isArithmetic(f) ? commonArithType(e, f) : ExprType::ErrorType);
    }

    void visit(EqualityOp& eq) override
    {
        using namespace type_check_detail;
        auto e = check(eq.getLHS());
        auto f = check(eq.getRHS());
        bool ok = !isError(e) && !isError(f) && (e == f || (isArithmetic(e) && isArithmetic(f)));
        eq.setType(ok ? ExprType::Boolean : ExprType::ErrorType);
    }

    void visit(RelationalOp& r) override
    {
        using namespace type_check_detail;
        auto e = check(r.getLHS());
        auto f = check(r.getRHS());
        r.setType(isArithmetic(e) && isArithmetic(f) ? ExprType::Boolean : ExprType::ErrorType);
    }

    void visit(BinaryLogicalOp& b) override
    {
        auto e = check(b.getLHS());
        auto f = check(b.getRHS());
        b.setType(e == ExprType::Boolean && f == ExprType::Boolean ? ExprType::Boolean
                                                                   : ExprType::ErrorType);
    }

    void visit(ConditionalOp& c) override
    {
        using namespace type_check_detail;
        auto e = check(c.getCondition());
        auto f = check(c.getExprTrue());
        auto g = check(c.getExprFalse());
        ExprType result = ExprType::ErrorType;
        if (e == ExprType::Boolean && !isError(f) && !isError(g)) {
            if (isArithmetic(f) && isArithmetic(g))
                result = commonArithType(f, g);
            else if (f == g)
                result = f;
        }
        c.setType(result);
    }
};

/// @brief Performs type checking on the expression @c expr, including all of
/// its subexpressions.
/// @param expr The expression, which is the root of the AST.
inline void
typeCheck(Expr& expr)
{
    TypeCheckVisitor visitor;
    expr.accept(visitor);
}

#endif // EXPR_TYPE_CHECK_HPP
